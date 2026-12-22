import sqlite3,json,os,secrets,io,textwrap,csv,html
from pathlib import Path
from fastapi import FastAPI,APIRouter,HTTPException,Request,Response,UploadFile
from fastapi.responses import FileResponse,JSONResponse
from PIL import Image,ImageDraw,ImageFont
import cv2,numpy as np
from backend.engine import *

root=Path(os.getenv('DG_DATA','data'))
root.mkdir(exist_ok=True)
from contextlib import contextmanager,closing
@contextmanager
def db():
    con=sqlite3.connect(root/'guard.db')
    con.execute('pragma foreign_keys=on')
    with closing(con),con:yield con
def read(sql,*args):
    with db() as d:return d.execute(sql,args).fetchall()
def insert(sql,*args):
    with db() as d:return d.execute(sql,args).lastrowid
def cases():
    return [dict(json.loads(v),id=i) for i,v in read('select id,value from cases order by id desc')]
def one(i):
    for c in cases():
        if c['id']==i:return c
    raise HTTPException(404,'Case not found')
def save(c,i=None,score=None):
    if c.image and not re.fullmatch(r'(demo|[a-f0-9]{32})',c.image):raise ValueError('Invalid image')
    if c.image and not (root/(c.image+'.png')).exists():raise ValueError('Missing image')
    if c.annotation and not c.image:raise ValueError('Attach an image first')
    p=read('select name,body from policies where id=?',c.policy)
    if not p or not read('select id from patients where id=?',c.patient):raise ValueError('Unknown policy or patient')
    result=verify(c,[h for h in cases() if h['patient']==c.patient and h['id']!=i], ' • '.join(p[0]),score)
    with db() as d:
        if i:
            old=one(i)
            if old['patient']!=c.patient:raise ValueError('Patient cannot change')
            d.execute('insert into events(cid,value) values(?,?)',(i,json.dumps(dict(previous=old))))
            d.execute('update cases set value=? where id=?',(json.dumps(result),i))
        else:i=d.execute('insert into cases(patient,value) values(?,?)',(c.patient,json.dumps(result))).lastrowid
    return dict(result,id=i)

def seed():
    with db() as d:d.executescript("""
    create table if not exists patients(id text primary key,name text);
    create table if not exists policies(id integer primary key,name text,body text);
    create table if not exists cases(id integer primary key,patient text references patients,value text);
    create index if not exists by_patient on cases(patient);
    create table if not exists events(id integer primary key,cid integer references cases,value text,created text default current_timestamp);
    """)
    if read('select id from patients'):return
    insert('insert into policies values(1,?,?)','Fictional • Harbor Dental v1 • 2026-01-01','Section 4. Restoration: plan required. Include an examination note and radiograph.')
    names='Alex Morgan,Noah Ellis,Maya Patel,Lily Park,Omar Khan,Grace Bell,Sam West,Amir Lane,Isla Reed,Eli Hayes,Aria Young,Ivan Cruz,Nora Ross,Theo Blake,Ava Hart,Jon King,Eva Stone,Leo Grant,Anna Chen,Mila Shah'.split(',')
    for j,n in enumerate(names):insert('insert into patients values(?,?)',f'DG-{j+1:03}',n)
    for j in range(30):
        k=j%10
        save(Case(patient=f'DG-{j%20+1:03}',date=f'2026-{9 if j<20 else 3:02}-{j%20+1:02}',image='' if k==3 else 'demo',annotation=None if k==3 else 14,
            notes={0:'Suspected caries on tooth #15.',1:'',4:'No caries #14. Caries #14.',5:'Possible fracture #14.',6:'No pain #14.'}.get(k,'Restoration #14.'),claim=16 if not k else 14,procedure='extraction' if j==27 else 'Restoration',plan='' if k==2 else 'Restoration',reference='SIM-'+str(j%20 if k==8 else j)),score=.38 if k==5 else None)
import shutil
assets=Path(__file__).resolve().parents[1]/'models'
shutil.copyfile(assets/'panorama.png',root/'demo.png')
seed()
app=FastAPI(title='DentalGuard AI')
api=APIRouter(prefix='/api/v1')
sessions=set()
def vision():
    try:
        from ml.teeth import load,predict
        load()
        return predict
    except (ImportError,OSError,RuntimeError):
        return None

@api.get('/masks/{key}')
def mask(key:str):
    fn=vision()
    if not fn:raise HTTPException(503,'Model unavailable')
    a=cv2.imread(str(image(key).path),0)
    out=np.zeros((*a.shape,4),np.uint8)
    out[fn(a)]=(235,215,20,255)
    return Response(cv2.imencode('.png',out)[1].tobytes(),media_type='image/png')
@app.middleware('http')
async def guard(req:Request,call_next):
    if req.method!='GET' and req.headers.get('x-dental')!='1':return JSONResponse({'detail':'Missing client header'},403)
    if int(req.headers.get('content-length','0'))>11000000:return JSONResponse({'detail':'10 MB limit'},413)
    if req.url.path.startswith('/api/') and not req.url.path.endswith(('/health','/auth/login')) and req.cookies.get('dg') not in sessions:return JSONResponse({'detail':'Login required'},401)
    res=await call_next(req)
    res.headers['Cache-Control']='no-store'
    return res
@app.exception_handler(ValueError)
async def bad(req,exc):return JSONResponse({'detail':str(exc)},422)
@api.get('/health')
def health():return {'ok':True,'locked':bool(os.getenv('DG_PASSWORD'))}
@api.post('/auth/login')
def login(body:dict,res:Response):
    if not secrets.compare_digest(str(body.get('password','')).encode(),os.getenv('DG_PASSWORD','').encode()):raise HTTPException(401,'Invalid password')
    token=secrets.token_hex(32)
    sessions.add(token)
    res.set_cookie('dg',token,httponly=True,samesite='strict')
    return health()
@api.post('/auth/logout')
def logout(req:Request):sessions.discard(req.cookies.get('dg'));return True
@api.get('/patients')
def patients():return [dict(id=i,name=n) for i,n in read('select * from patients')]
@api.post('/patients')
def patient(body:dict):
    n=str(body.get('name','')).strip()
    if not 1<=len(n)<=80:raise ValueError('Enter a patient alias')
    i='DG-'+secrets.token_hex(4)
    insert('insert into patients values(?,?)',i,n)
    return dict(id=i,name=n)
@api.get('/patients/{id}')
@api.get('/timeline/{id}')
def timeline(id:str):return sorted([c for c in cases() if c['patient']==id],key=lambda c:c['date'])
api.get('/cases')(cases)
api.post('/clinical/extract')(extract)
@api.post('/cases')
def create(c:Case):return save(c)
@api.post('/verification/run')
def run(c:Case,id:int):return save(c,id,one(id)['score'] if c.image=='demo' else None)
@api.get('/verification/{id}')
@api.get('/cases/{id}')
def get(id:int):return one(id)
class Decision(BaseModel):
    status:Literal['Confirmed','Rejected','Evidence requested','Reviewed']
    comment:str=Field('',max_length=2000)
    issue:str=''
@api.post('/reviews')
@api.patch('/reviews/{id}')
def review(id:int,b:Decision):
    c=one(id)
    if b.issue:
        item=next((a for a in c['issues'] if a['id']==b.issue),None)
        if not item:raise ValueError('Refresh stale finding')
        item['status']=b.status
    else:c['status']=b.status
    with db() as d:
        d.execute('update cases set value=? where id=?',(json.dumps(c),id))
        d.execute('insert into events(cid,value) values(?,?)',(id,b.model_dump_json()))
    return c
@api.get('/reviews')
def reviews():return [dict(case=i,time=t,**json.loads(v)) for i,v,t in read('select cid,value,created from events order by id desc')]
@api.post('/radiographs/upload')
async def upload(file:UploadFile):
    from PIL import ImageOps
    try:
        im=Image.open(io.BytesIO(await file.read(10000001)))
        if im.format not in ('PNG','JPEG') or im.width*im.height>16000000:raise ValueError()
        im=ImageOps.exif_transpose(im).convert('L')
    except Exception:raise ValueError('Expected JPEG or PNG under 16 MP')
    key=uuid.uuid4().hex
    im.save(root/(key+'.png'))
    return key
@api.get('/images/{key}')
def image(key:str):
    if not re.fullmatch('demo|[a-f0-9]{32}',key) or not (root/(key+'.png')).exists():raise HTTPException(404)
    return FileResponse(root/(key+'.png'))
@api.post('/radiographs/analyze')
def analyze(key:str):
    a=cv2.imread(str(image(key).path),0)
    b=cv2.createCLAHE(2).apply(cv2.medianBlur(a,3))
    cv2.imwrite(str(root/(key+'enhanced.png')),b)
    return dict(mean_gray=float(a.mean()),laplacian_variance=float(cv2.Laplacian(a,cv2.CV_64F).var()),prediction=None)
def condition_report():
    if not all((assets/name).exists() for name in ('conditions.pt','conditions.json')):
        return None
    try:
        from ml.conditions import load,REVIEW_HOLD
        load()
        return dict(json.loads((assets/'conditions.json').read_text()),hold=sorted(REVIEW_HOLD))
    except (ImportError,RuntimeError,OSError,ValueError):
        return None

@api.post('/conditions/{key}')
def conditions(key:str):
    source=image(key)
    if not condition_report():raise HTTPException(503,'Condition model unavailable')
    from ml.conditions import infer
    return infer(cv2.imread(str(source.path),0))

@api.get('/models')
def models():
    import shutil,subprocess
    return dict(detector=(assets/'detector.pt').exists() and (assets/'detector.json').exists(),conditions=condition_report(),vision='STS U-Net • tooth regions only' if vision() else 'Unavailable',metrics=json.loads((assets/'metrics.json').read_text())['test'],verification='Rules 1.0',device='CPU',gpu=subprocess.getoutput('nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv') if shutil.which('nvidia-smi') else 'No NVIDIA utility')
@api.get('/documents')
def docs():return [dict(id=i,name=n,body=b) for i,n,b in read('select * from policies')]
@api.post('/documents/ingest')
async def ingest(file:UploadFile):
    data=await file.read(2000001)
    if len(data)>2000000:raise ValueError('2 MB policy limit')
    if file.filename.lower().endswith('.pdf'):
        import pypdf
        body='\f'.join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(data)).pages)
    elif file.filename.lower().endswith(('.md','.txt','.csv','.json')):body=data.decode('utf8')
    else:raise ValueError('Unsupported document')
    if not body.strip():raise ValueError('No readable text')
    return insert('insert into policies(name,body) values(?,?)',file.filename,body)
@api.post('/assistant/chat')
@api.post('/retrieval/search')
def search(b:dict):
    q=set(re.findall(r'\w{4,}',b['query'].lower()))
    c=one(b['id'])
    if q & {'conflict','missing','teeth','findings','mismatch'}:return [a['detail'] for a in c['issues']] or ['No flagged conflicts']
    from backend.retrieval import retrieve
    return retrieve(b['query'],next(p for p in docs() if p['id']==c['policy'])) or ['Insufficient evidence']
@api.get('/reports/{id}')
@api.get('/reports/{id}/pdf')
def report(id:int,req:Request,fmt:str='json'):
    c=dict(case=one(id),reviews=[r for r in reviews() if r['case']==id],limitations='Research only. No diagnostic inference. Real STS panorama / Wang et al. CC BY 4.0. Demo notes, markers and scores are fictional.')
    s=json.dumps(c,indent=2,ensure_ascii=False)
    if req.url.path.endswith('/pdf'):
        pages=[]
        lines=[l for row in s.splitlines() for l in textwrap.wrap(row,94)]
        for i in range(0,len(lines),53):
            page=Image.new('RGB',(1240,1754),'white')
            draw=ImageDraw.Draw(page)
            draw.text((72,60),'DentalGuard AI   /   Research only   /   Case '+str(id),fill='#2563eb',font_size=38)
            draw.multiline_text((72,150),'\n'.join(lines[i:i+53]),fill='#101828',font_size=21,spacing=6)
            pages.append(page)
        out=io.BytesIO()
        pages[0].save(out,'PDF',save_all=True,append_images=pages[1:])
        return Response(out.getvalue(),media_type='application/pdf')
    if fmt=='html':return Response('<pre>'+html.escape(s)+'</pre>',media_type='text/html')
    if fmt=='csv':
        out=io.StringIO()
        csv.writer(out).writerows([(k,json.dumps(v)) for k,v in c.items()])
        return Response(out.getvalue(),media_type='text/csv')
    return c
@api.post('/detections/{key}')
def detections(key:str):
    source=image(key)
    try:
        from ml.detector import localize
        return localize(cv2.imread(str(source.path),0))
    except (ImportError,RuntimeError,OSError) as exc:
        raise HTTPException(503,'Detector unavailable') from exc

@api.get('/preview/example')
def preview_example():
    return FileResponse(assets/'region_example.png')

@api.post('/preview')
async def preview(req:Request):
    from PIL import ImageOps
    from starlette.concurrency import run_in_threadpool
    data=bytearray()
    async for chunk in req.stream():
        if len(data)+len(chunk)>10000000:raise HTTPException(413,'Choose an image under 10 MB.')
        data.extend(chunk)
    try:
        im=Image.open(io.BytesIO(data))
        if im.format not in ('JPEG','PNG') or im.width*im.height>16000000 or getattr(im,'n_frames',1)!=1:
            raise ValueError()
        gray=ImageOps.exif_transpose(im).convert('L')
    except Exception:
        raise HTTPException(422,'Choose a single JPEG or PNG up to 16 megapixels.')
    if gray.width<1.5*gray.height:
        raise HTTPException(422,'This model requires a wide adult panoramic X-ray. Check the image orientation.')
    if min(gray.size)<128 or np.asarray(gray).std()<2:
        raise HTTPException(422,'The image is too small or lacks visible contrast.')
    return await run_in_threadpool(preview_models,gray)

def preview_models(gray):
    import base64
    from ml.detector import localize
    from ml.teeth import predict
    from ml.conditions import infer
    arr=np.array(gray)
    detection=localize(arr)
    flag=infer(arr)
    thumb=gray.copy()
    thumb.thumbnail((2048,1024))
    mask=predict(np.asarray(thumb))
    pixels=np.zeros((*mask.shape,4),dtype='uint8')
    pixels[mask]=(80,240,190,130)
    def png(a):
        return 'data:image/png;base64,'+base64.b64encode(cv2.imencode('.png',a)[1]).decode()
    return dict(**detection,flags=flag['review'],mask=png(pixels),image=png(np.asarray(thumb)),width=gray.width,height=gray.height)
app.include_router(api)







