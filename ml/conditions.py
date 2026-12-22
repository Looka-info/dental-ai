"""Research-only, box-supervised multilabel classification of adult panoramic films."""
from pathlib import Path
import sys,hashlib,json,zipfile,time
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/'data'/d) for d in ('lib','deps'))
import numpy as np
if __name__=='__main__' and '--cuda' in sys.argv:
    sys.path.insert(0,str(ROOT/'data/cuda'))
import cv2,torch
from torch import nn
from torch.nn import functional as F
torch.set_num_threads(4)
cv2.setNumThreads(1)
GPU_RUN=__name__=='__main__' and '--cuda' in sys.argv
OUT=ROOT/'models'/('gpu' if GPU_RUN else '.')
CKPT=OUT/'conditions.pt'
METRICS=OUT/'conditions.json'
LABELS={0:'Implant',1:'Prosthetic restoration',2:'Filling',3:'Endodontic treatment',
        4:'Caries',5:'Bone resorption',6:'Impacted tooth',7:'Apical periodontitis',
        8:'Root fragment',9:'Furcation lesion',12:'Orthodontic device',13:'Surgical device'}
W,H=384,192
SEED=119
# Post-evaluation safety hold. Original metrics and thresholds remain unchanged.
REVIEW_HOLD={'Caries','Surgical device'}
def conv(a,b,k=3,s=1):
    return nn.Sequential(nn.Conv2d(a,b,k,s,(k-1)//2,bias=False),nn.BatchNorm2d(b),nn.SiLU())
class Residual(nn.Module):
    def __init__(self,n):
        super().__init__()
        self.branch=nn.Sequential(conv(n,n),conv(n,n))
    def forward(self,x):return x+self.branch(x)
def network():
    return nn.Sequential(conv(1,24,4,4),conv(24,32,3,2),Residual(32),conv(32,48),
        Residual(48),Residual(48),conv(48,64),nn.Dropout2d(.10),nn.Conv2d(64,len(LABELS),1))
def resize(im):
    return cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA)
def normal(x):
    return (x-x.mean((2,3),keepdim=True))/x.std((2,3),keepdim=True).clamp_min(1.)
def scores(out):
    # Average the three strongest spatial activations per label
    return out.flatten(2).topk(3).values.mean(2)
def target(text):
    t=np.zeros((len(LABELS),H//8,W//8),np.float32)
    for line in text.splitlines():
        if not line.strip():continue
        c,x,y,w,h=map(float,line.split())
        if c not in LABELS:continue
        if not (0<=x<=1 and 0<=y<=1 and w>0 and h>0):raise ValueError(line)
        cy,cx=H//8,W//8
        x0,x1=max(0,int((x-w*.35)*cx)),min(cx,int((x+w*.35)*cx)+1)
        y0,y1=max(0,int((y-h*.35)*cy)),min(cy,int((y+h*.35)*cy)+1)
        t[list(LABELS).index(c),y0:y1,x0:x1]=1
    return t
def read_data(path):
    rng=np.random.default_rng(SEED)
    seen=set()
    signatures=[]
    exclusions={}
    splits={}
    manifest={}
    with zipfile.ZipFile(path) as z:
        for folder,key,limit in [('train','train',1000),('valid','validation',None),('test','test',None),
                ('test_alte_cabinete/Ext-validation','external',None)]:
            xs=[];ys=[];ids=[]
            exclusions[key]={'bad_labels':0,'duplicates':0}
            names=sorted(n for n in z.namelist() if n.startswith(folder+'/images/') and n.lower().endswith(('.jpg','.jpeg','.png')))
            for name in rng.permutation(names):
                label=folder+'/labels/'+Path(name).stem+'.txt'
                text=z.read(label).decode('utf-8-sig')
                try:
                    labels=target(text)
                except ValueError:
                    exclusions[key]['bad_labels']+=1
                    continue
                image=cv2.imdecode(np.frombuffer(z.read(name),np.uint8),0)
                if image is None:raise ValueError(name)
                a=resize(image)
                digest=hashlib.sha256(a.tobytes()).hexdigest()
                # Suppress close copies in the same orientation, even after JPEG recompression.
                thumb=cv2.resize(a,(32,16),interpolation=cv2.INTER_AREA).astype(np.float32)
                signature=np.packbits(thumb>thumb.mean()).tobytes()
                bits=int.from_bytes(signature,'big')
                if digest in seen or any((bits^prior).bit_count()<=4 for prior in signatures):
                    exclusions[key]['duplicates']+=1
                    continue
                signatures.append(bits)
                seen.add(digest)
                xs.append(a);ys.append(labels);ids.append(digest)
                if len(xs)==limit:break
            if limit and len(xs)!=limit:raise ValueError('Insufficient distinct training images')
            manifest[key]=ids
            splits[key]=(normal(torch.from_numpy(np.stack(xs))[:,None].float()),torch.tensor(np.stack(ys)))
            print(key,len(xs),splits[key][1].amax((2,3)).sum(0).tolist(),flush=True)
    (OUT/'condition_splits.json').write_text(json.dumps(manifest))
    (OUT/'condition_exclusions.json').write_text(json.dumps(exclusions,indent=2))
    return splits
def measures(y,s,threshold=None):
    # Rank ties as a group. AP is undefined if there are no positives.
    y=y.astype(bool)
    order=np.argsort(-s)
    end=np.r_[np.flatnonzero(np.diff(s[order])),len(s)-1]
    tp=np.cumsum(y[order])[end]
    precision=tp/(end+1)
    ap=float((np.diff(np.r_[0,tp])*precision).sum()/y.sum()) if y.any() else None
    if threshold is None:
        f=2*tp/(end+1+y.sum())
        threshold=float(s[order[end[f.argmax()]]])
    pred=s>=threshold
    a=int((y&pred).sum());b=int((~y&pred).sum());c=int((y&~pred).sum())
    return dict(positive=int(y.sum()),total=len(y),ap=ap,threshold=threshold,tp=a,fp=b,fn=c,
        precision=a/max(1,a+b),recall=a/max(1,a+c),f1=2*a/max(1,2*a+b+c))
@torch.inference_mode()
def evaluate(net,pair,settings=None):
    net.eval()
    x,t=pair
    s=torch.cat([scores(net(a)) for a in x.split(16)]).cpu().numpy()
    y=t.amax((2,3)).cpu().numpy()
    return {k:measures(y[:,i],s[:,i],settings[k]['threshold'] if settings else None) for i,k in enumerate(LABELS.values())}
@lru_cache(maxsize=1)
def load():
    net=network()
    net.load_state_dict(torch.load(CKPT,map_location='cpu',weights_only=True))
    return net.eval()
def train():
    from download_conditions import verify
    if GPU_RUN and not torch.cuda.is_available():
        raise RuntimeError('CUDA requested but unavailable. Refusing to train on CPU.')
    device=torch.device('cuda:0' if GPU_RUN else 'cpu')
    runtime=dict(device=str(device),torch=str(torch.__version__),cuda=torch.version.cuda,
                 batch_size=16,seed=SEED,precision='float32')
    if GPU_RUN:
        runtime.update(gpu=torch.cuda.get_device_name(0),capability=torch.cuda.get_device_capability(0),
                       total_bytes=torch.cuda.get_device_properties(0).total_memory)
        torch.cuda.reset_peak_memory_stats()
    print('Training runtime',runtime,flush=True)
    path=ROOT/'data/dental.zip'
    if not verify(path):raise ValueError('Incorrect archive checksum')
    OUT.mkdir(exist_ok=True)
    torch.manual_seed(SEED)
    data=read_data(path)
    baseline=ROOT/'models/condition_splits.json'
    if GPU_RUN and baseline.exists() and json.loads(baseline.read_text())!=json.loads((OUT/'condition_splits.json').read_text()):
        raise ValueError('Image partitions differ from the CPU run')
    data={key:(a.to(device),b.to(device)) for key,(a,b) in data.items()}
    x,t=data['train']
    net=network().to(device=device,memory_format=torch.channels_last)
    opt=torch.optim.AdamW(net.parameters(),lr=.002)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T_max=14,eta_min=.00018)
    best=-1;history=[];elapsed=[];steps=0
    for epoch in range(14):
        start=time.monotonic()
        net.train()
        for ids in torch.randperm(len(x),device=device).split(16):
            a,b=x[ids],t[ids]
            if torch.rand(())<.5:a,b=a.flip(3),b.flip(3)
            a=a*(.85+.3*torch.rand(len(ids),1,1,1,device=device))
            logits=net(a)
            error=F.binary_cross_entropy_with_logits(logits,b,reduction='none')
            focal=error*(logits.sigmoid()-b).square()*(1+4*b)
            loss=10*focal.mean()+F.binary_cross_entropy_with_logits(scores(logits),b.amax((2,3)))
            opt.zero_grad()
            loss.backward()
            if steps==0:
                runtime.update(parameter_device=str(next(net.parameters()).device),
                               gradient_device=str(next(net.parameters()).grad.device),
                               loss_device=str(loss.device))
                if GPU_RUN and not (loss.is_cuda and all(p.is_cuda and p.grad.is_cuda for p in net.parameters())):
                    raise RuntimeError('CUDA training check failed')
                print('Verified first backward pass',runtime,flush=True)
            opt.step()
            steps+=1
        sched.step()
        val=evaluate(net,data['validation'])
        mean=float(np.mean([v['ap'] for v in val.values() if v['ap'] is not None]))
        history.append(mean)
        elapsed.append(time.monotonic()-start)
        print('epoch',epoch+1,'validation macro AP',round(mean,4),'seconds',round(time.monotonic()-start,1),flush=True)
        if mean>best:
            torch.save({k:v.detach().cpu() for k,v in net.state_dict().items()},OUT/'candidate.pt')
            best=mean; chosen=epoch+1;settings=val
    net.load_state_dict(torch.load(OUT/'candidate.pt',weights_only=True))
    for v in settings.values():
        v['enabled']=bool(v['positive']>=10 and v['ap']>=v['positive']/v['total']+.1 and v['precision']>=.6)
    report=dict(train_size=len(x),epoch=chosen,validation_history=history,validation=settings,
                test=evaluate(net,data['test'],settings),external=evaluate(net,data['external'],settings))
    runtime.update(steps=steps,epoch_seconds=elapsed,training_and_validation_seconds=sum(elapsed))
    if GPU_RUN:
        torch.cuda.synchronize()
        runtime.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                       peak_reserved_bytes=torch.cuda.max_memory_reserved())
    runtime['checkpoint_sha256']=hashlib.sha256((OUT/'candidate.pt').read_bytes()).hexdigest()
    report['runtime']=runtime
    print('Completed',runtime,flush=True)
    (OUT/'candidate.pt').replace(CKPT)
    METRICS.write_text(json.dumps(report,indent=2))
    for k,v in report['test'].items():print(k,v['positive'],v['ap'],v['f1'],settings[k]['enabled'])
@torch.inference_mode()
def infer(image):
    if image.shape[1]/image.shape[0]<1.5:
        return dict(review=[],withheld=list(LABELS.values()),reason='Adult panoramic format required')
    settings=json.loads(METRICS.read_text())['validation']
    raw=scores(load()(normal(torch.from_numpy(resize(image))[None,None].float())))[0].tolist()
    review=[];withheld=[]
    for name,score in zip(LABELS.values(),raw):
        rule=settings[name]
        if name in REVIEW_HOLD or not rule['enabled']:withheld.append(name)
        elif score>=rule['threshold']:review.append(name)
    return dict(review=review,withheld=withheld,reason='Image-level research model. Confirm against original evidence.')
if __name__=='__main__':train()



