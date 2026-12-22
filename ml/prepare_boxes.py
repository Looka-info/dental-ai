"""Reconstruct the classifier splits at higher resolution, retaining YOLO boxes."""
from conditions import *
from download_conditions import verify
def prepare():
    path=ROOT/'data/dental.zip'
    if not verify(path):raise ValueError('Archive checksum mismatch')
    manifest=json.loads((OUT/'condition_splits.json').read_text())
    rng=np.random.default_rng(SEED)
    with zipfile.ZipFile(path) as z:
        for folder,key in [('train','train'),('valid','validation'),('test','test'),('test_alte_cabinete/Ext-validation','external')]:
            imgs=[];boxes=[];names=sorted(n for n in z.namelist() if n.startswith(folder+'/images/') and n.lower().endswith(('.jpg','.jpeg','.png')))
            for n in rng.permutation(names):
                text=z.read(folder+'/labels/'+Path(n).stem+'.txt').decode('utf-8-sig')
                try:target(text)
                except ValueError:continue
                im=cv2.imdecode(np.frombuffer(z.read(n),np.uint8),0)
                if hashlib.sha256(resize(im).tobytes()).hexdigest()!=manifest[key][len(imgs)]:continue
                imgs.append(cv2.resize(im,(512,256),interpolation=cv2.INTER_AREA))
                box=[]
                for line in text.splitlines():
                    if not line.strip():continue
                    c,x,y,w,h=map(float,line.split())
                    if c in LABELS:box.append([list(LABELS).index(c),x,y,w,h])
                boxes.append(box)
                if len(imgs)==len(manifest[key]):break
            if len(imgs)!=len(manifest[key]):raise RuntimeError(key)
            np.savez(ROOT/'data'/('boxes_'+key+'.npz'),images=np.stack(imgs),boxes=json.dumps(boxes),ids=manifest[key])
            print(key,len(imgs),sum(map(len,boxes)),flush=True)
if __name__=='__main__':prepare()
