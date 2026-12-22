"""Center-based detector for the twelve original condition classes."""
from pathlib import Path
import sys,time,json,hashlib
if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'data/cuda'))
    from conditions import *
else:
    from .conditions import *
K=len(LABELS)
NAMES=list(LABELS.values())
MODEL=OUT/'detector.pt'
REPORT=OUT/'detector.json'
def detector():
    body=network()
    body[-1]=nn.Conv2d(64,5*K,1)
    nn.init.constant_(body[-1].bias[:K],-4)
    nn.init.zeros_(body[-1].bias[K:])
    return body
def dataset(split):
    with np.load(ROOT/'data'/('boxes_'+split+'.npz')) as d:
        if d['ids'].tolist()!=json.loads((OUT/'condition_splits.json').read_text())[split]:raise ValueError('Split mismatch')
        return torch.from_numpy(d['images'])[:,None],json.loads(d['boxes'].item())
def encode(boxes):
    indices=[];values=[];seen=set()
    for i,items in enumerate(boxes):
        for c,x,y,w,h in items:
            col=min(int(x*64),63);row=min(int(y*32),31)
            index=(i,c,row,col)
            if index in seen:continue
            seen.add(index)
            indices.append(index)
            values.append([x*64-col,y*32-row,np.log(w*64/3),np.log(h*32/4)])
    return torch.tensor(indices,dtype=torch.long).T,torch.tensor(values,dtype=torch.float32)
def decode(outputs):
    out=outputs.view(-1,5,K,32,64)
    p=out[:,0].sigmoid()
    # Allow adjacent small objects. Suppress duplicate boxes after decoding.
    s,j=p.flatten(1).topk(120,1)
    loc=out[:,1:].flatten(2).gather(2,j[:,None].expand(-1,4,-1))
    x=(j%64+loc[:,0])/64
    y=((j//64)%32+loc[:,1])/32
    w=loc[:,2].clamp(-4,3).exp()*3/64
    h=loc[:,3].clamp(-4,3).exp()*4/32
    batch=torch.stack((j//2048,s,x-w/2,y-h/2,w,h),2).cpu().numpy()
    result=[]
    for pred in batch:
        pred=pred[pred[:,1]>.05]
        if not len(pred):result.append([]);continue
        b=pred[:,2:].copy()
        b[:,0]+=pred[:,0]*5
        keep=cv2.dnn.NMSBoxes(b.tolist(),pred[:,1].tolist(),.05,.35)
        result.append(pred[np.asarray(keep,dtype=int).reshape(-1)].tolist())
    return result
def evaluate(pred,boxes,cut=.5,settings=None):
    results={}
    for c,name in enumerate(NAMES):
        events=[];count=0
        for items,truth in zip(pred,boxes):
            gt=np.array([v[1:] for v in truth if v[0]==c],dtype=float).reshape(-1,4)
            count+=len(gt)
            if len(gt):gt[:,:2]-=gt[:,2:]/2
            found=set()
            for label,s,x,y,w,h in items:
                if label!=c:continue
                hit=False
                if len(gt):
                    inter=np.maximum(0,np.minimum(gt[:,:2]+gt[:,2:],[x+w,y+h])-np.maximum(gt[:,:2],[x,y])).prod(1)
                    iou=inter/(w*h+gt[:,2]*gt[:,3]-inter)
                    for k in np.argsort(-iou):
                        if iou[k]<cut:break
                        if k not in found:
                            found.add(k);hit=True;break
                events.append((s,hit))
        events.sort(key=lambda v:-v[0])
        tp=np.cumsum([v[1] for v in events])
        prec=tp/np.arange(1,len(events)+1)
        recall=tp/max(1,count)
        ap=float(np.sum(np.diff(np.r_[0,recall])*np.maximum.accumulate(prec[::-1])[::-1]))
        if settings is None:
            best=int(np.argmax(2*tp/(count+np.arange(1,len(events)+1)))) if events else -1
            threshold=events[best][0] if best>=0 else 1.
        else:threshold=settings[name]['threshold']
        n=sum(s>=threshold for s,_ in events)
        a=int(tp[n-1]) if n else 0
        results[name]=dict(ap=ap if count else None,objects=count,threshold=threshold,tp=a,fp=n-a,fn=count-a,
            precision=a/max(1,n),recall=a/max(1,count),f1=2*a/max(1,n+count))
    return results
def mean_ap(rows):return float(np.mean([r['ap'] for r in rows.values() if r['ap'] is not None]))
@torch.inference_mode()
def run(net,images):
    net.eval()
    device=next(net.parameters()).device
    return [r for sub in images.split(8) for r in decode(net(normal(sub.to(device).float())))]
def train():
    if not torch.cuda.is_available():raise RuntimeError('CUDA required')
    torch.manual_seed(119)
    torch.cuda.reset_peak_memory_stats()
    meta=dict(gpu=torch.cuda.get_device_name(),torch=str(torch.__version__),cuda=torch.version.cuda,batch=8,accumulation=4)
    print(meta,flush=True)
    x,boxes=dataset('train')
    vx,vg=dataset('validation')
    ix,vals=encode(boxes)
    print('train',len(x),'objects',sum(map(len,boxes)),'center targets',len(vals),flush=True)
    net=detector()
    source=torch.load(OUT/'gpu/conditions.pt',weights_only=True,map_location='cpu')
    net.load_state_dict({k:v for k,v in source.items() if not k.startswith('8.')},strict=False)
    net.to('cuda',memory_format=torch.channels_last)
    opt=torch.optim.AdamW([{'params':net[:-1].parameters(),'lr':.0007},{'params':net[-1].parameters(),'lr':.003}])
    scheduler=torch.optim.lr_scheduler.CosineAnnealingLR(opt,50,eta_min=.00006)
    x=x.cuda()
    history=[];best=-1;steps=0
    for epoch in range(1,51):
        net.train()
        start=time.monotonic()
        opt.zero_grad(set_to_none=True)
        total=0
        for i,ids in enumerate(torch.randperm(len(x)).split(8)):
            a=normal(x[ids.cuda()].float())
            ind,t=encode([boxes[k] for k in ids.tolist()])
            n,c,r,col=ind.cuda()
            t=t.cuda()
            if torch.rand(())<.5:
                a=a.flip(3);col=63-col;t[:,0]=1-t[:,0]
            a=a*(.9+.2*torch.rand(len(ids),1,1,1,device='cuda'))
            out=net(a).view(-1,5,K,32,64)
            logits=out[:,0]
            pos=logits[n,c,r,col]
            neg=F.softplus(logits)*logits.sigmoid().square()
            neg[n,c,r,col]=0
            focal=(neg.sum()+(F.softplus(-pos)*(-pos).sigmoid().square()).sum())/max(len(t),1)
            reg=out[n,1:,c,r,col]
            loss=focal+3*F.smooth_l1_loss(reg,t,beta=.12)
            group=min(4,125-(i//4)*4)
            (loss/group).backward()
            total+=loss.detach()
            if steps==0 and i==0:
                assert loss.is_cuda and all(p.grad.is_cuda for p in net.parameters())
                meta['gradient_device']=str(net[-1].weight.grad.device)
                print('First backward pass',meta,flush=True)
            if (i+1)%4==0 or i==124:
                torch.nn.utils.clip_grad_norm_(net.parameters(),5.)
                opt.step();steps+=1
                opt.zero_grad(set_to_none=True)
        scheduler.step()
        rows=evaluate(run(net,vx),vg)
        score=mean_ap(rows)
        record=dict(epoch=epoch,loss=float(total)/125,map50=score,seconds=time.monotonic()-start)
        print(record,flush=True)
        history.append(record)
        if score>best:
            best=score;chosen=epoch;settings=rows
            torch.save({k:v.detach().cpu() for k,v in net.state_dict().items()},OUT/'detector_best.tmp')
        if epoch-chosen>=7:break
    net.load_state_dict(torch.load(OUT/'detector_best.tmp',weights_only=True))
    for name,m in settings.items():
        m['show']=bool(m['objects']>=15 and (m['ap'] or 0)>=.25 and m['precision']>=.5 and name not in REVIEW_HOLD)
    meta.update(steps=steps,peak_allocated=torch.cuda.max_memory_allocated(),peak_reserved=torch.cuda.max_memory_reserved())
    report=dict(runtime=meta,history=history,best_epoch=chosen,validation=settings)
    for key in ['test','external']:
        images,truth=dataset(key)
        pred=run(net,images)
        stats=[evaluate(pred,truth,.5+.05*i,settings) for i in range(10)]
        report[key]=dict(count=len(images),map50=mean_ap(stats[0]),map50_95=float(np.mean([mean_ap(s) for s in stats])),labels=stats[0])
        print(key,report[key]['map50'],report[key]['map50_95'],flush=True)
    (OUT/'detector_best.tmp').replace(MODEL)
    report['sha256']=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    REPORT.write_text(json.dumps(report,indent=2))
if __name__=='__main__':train()

@lru_cache(maxsize=1)
def load_detector():
    metadata=json.loads((OUT/'oriented/results.json').read_text())
    weights=OUT/'oriented/detector.pt'
    if hashlib.sha256(weights.read_bytes()).hexdigest()!=metadata['sha256']:
        raise RuntimeError('Checkpoint and report do not match')
    net=detector()
    net.load_state_dict(torch.load(weights,map_location='cpu',weights_only=True))
    # Post-evaluation display hold. Preserve original validation metrics.
    for name,rule in metadata['validation'].items():
        rule['show']=name in ('Impacted tooth','Endodontic treatment')
    return net.eval(),metadata

def localize(image):
    if image.shape[1]<image.shape[0]*1.5:
        raise ValueError('Expected an adult panoramic radiograph')
    net,report=load_detector()
    arr=cv2.resize(image,(512,256),interpolation=cv2.INTER_AREA)
    items=run(net,torch.from_numpy(arr)[None,None])[0]
    boxes=[]
    for c,s,x,y,w,h in items:
        name=NAMES[int(c)]
        rule=report['validation'][name]
        if not rule['show'] or s<rule['threshold']:continue
        left,top=max(0,x),max(0,y)
        right,bottom=min(1,x+w),min(1,y+h)
        if right>left and bottom>top:
            boxes.append(dict(label=name,score=round(s,3),x=left,y=top,w=right-left,h=bottom-top))
    return dict(boxes=boxes,enabled=[k for k,v in report['validation'].items() if v['show']])


