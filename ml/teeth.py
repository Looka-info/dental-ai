"""Train and serve a compact binary tooth segmenter on STS adult panoramics."""
import sys, json, hashlib, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT/'data'/p) for p in ('lib','deps'))
import cv2, numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from functools import lru_cache
OUT=ROOT/'models'
WEIGHTS=OUT/'teeth.pt'
torch.set_num_threads(4)
cv2.setNumThreads(1)

def block(a,b):
    return nn.Sequential(nn.Conv2d(a,b,3,padding=1,bias=False),nn.BatchNorm2d(b),nn.ReLU(),
                         nn.Conv2d(b,b,3,padding=1,bias=False),nn.BatchNorm2d(b),nn.ReLU())
class Teeth(nn.Module):
    def __init__(self):
        super().__init__()
        self.a=block(1,8)
        self.b=block(8,16)
        self.c=block(16,32)
        self.d=block(32,48)
        self.u=block(80,32)
        self.v=block(48,16)
        self.w=nn.Sequential(block(24,8),nn.Conv2d(8,1,1))
    def forward(self,x):
        def up(x,y):return torch.cat((F.interpolate(x,scale_factor=2),y),1)
        a=self.a(x)
        b=self.b(F.max_pool2d(a,2))
        c=self.c(F.max_pool2d(b,2))
        d=self.d(F.max_pool2d(c,2))
        return self.w(up(self.v(up(self.u(up(d,c)),b)),a))

def prepare(image):
    a=cv2.resize(image,(192,96),interpolation=cv2.INTER_AREA).astype(np.float32)
    return (a-a.mean())/max(float(a.std()),1.)

@lru_cache(maxsize=1)
def load():
    model=Teeth()
    model.load_state_dict(torch.load(WEIGHTS,map_location='cpu',weights_only=True))
    return model.eval()

@torch.inference_mode()
def predict(image):
    score=load()(torch.from_numpy(prepare(image))[None,None])[0,0].sigmoid().numpy()
    return cv2.resize(score,(image.shape[1],image.shape[0]))>=.5

def train():
    import pyarrow.parquet as pq
    OUT.mkdir(exist_ok=True)
    path=ROOT/'data/adult.parquet'
    torch.manual_seed(42)
    rng=np.random.default_rng(42)
    ids=[]; images=[]; masks=[]; seen=set()
    def decode(field):
        return cv2.imdecode(np.frombuffer(field['bytes'],np.uint8),0)
    for batch in pq.ParquetFile(path).iter_batches(batch_size=32):
        for row in batch.to_pylist():
            image=decode(row['image'])
            mask=decode(row['mask'])
            assert image.shape==mask.shape and mask.min()==0 
            if mask.max()==0:continue
            digest=hashlib.sha256(image.tobytes()).digest()
            if digest in seen:continue
            seen.add(digest)
            ids.append(row['sample_id'])
            images.append(prepare(image))
            masks.append(cv2.resize(mask,(192,96),interpolation=cv2.INTER_NEAREST)>0)
    assert len(ids)==len(set(ids))
    idx=rng.permutation(len(ids))
    train,val,test=np.split(idx,[int(len(idx)*.8),int(len(idx)*.9)])
    splits={k:[ids[i] for i in s] for k,s in [('train',train),('validation',val),('test',test)]}
    (OUT/'split.json').write_text(json.dumps(splits))
    print('Unique images',len(ids),ids[test[0]],flush=True)
    x=torch.from_numpy(np.array(images))[:,None]
    y=torch.from_numpy(np.array(masks))[:,None].float()
    model=Teeth().to(memory_format=torch.channels_last)
    opt=torch.optim.AdamW(model.parameters(),lr=.003)
    @torch.inference_mode()
    def evaluate(m,group):
        m.eval()
        result=[]
        for sub in np.array_split(group,10):
            pred=m(x[sub])>=0
            target=y[sub].bool()
            tp=(pred&target).sum((1,2,3)).float()
            a=pred.sum((1,2,3)); b=target.sum((1,2,3))
            result.extend(torch.stack([2*tp/(a+b),tp/(a+b-tp),tp/a.clamp_min(1),tp/b.clamp_min(1)],1).tolist())
        return dict(zip(['dice','iou','precision','recall'],np.mean(result,axis=0).tolist()))
    best=-1; history=[]
    for epoch in range(8):
        start=time.monotonic()
        model.train()
        for sub in np.array_split(rng.permutation(train),len(train)//16):
            a,b=x[sub],y[sub]
            if rng.random()<.5:a,b=a.flip(3),b.flip(3)
            opt.zero_grad()
            logits=model(a)
            p=logits.sigmoid()
            loss=F.binary_cross_entropy_with_logits(logits,b)+1-2*(p*b).sum()/(p.sum()+b.sum())
            loss.backward()
            opt.step()
        metrics=evaluate(model,val)
        history.append(metrics)
        print(epoch+1,metrics,round(time.monotonic()-start,1),flush=True)
        if metrics['dice']>best:
            torch.save(model.state_dict(),WEIGHTS)
            best=metrics['dice']
            chosen=epoch+1
    results=dict(counts={k:len(v) for k,v in splits.items()},validation=history,best_epoch=chosen,
                 test=evaluate(load(),test),demo=ids[test[0]],sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    (OUT/'metrics.json').write_text(json.dumps(results,indent=2))
    print(results['test'])
    for batch in pq.ParquetFile(path).iter_batches(batch_size=16):
        for row in batch.to_pylist():
            if row['sample_id']==results['demo']:
                image=decode(row['image'])
                cv2.imwrite(str(OUT/'panorama.png'),image)
                cv2.imwrite(str(OUT/'prediction.png'),predict(image).astype('uint8')*255)
                return
if __name__=='__main__':train()

