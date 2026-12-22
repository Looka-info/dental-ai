"""100 orientations per source film. Training only, no laterality labels."""
from pathlib import Path
import sys
if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'data/cuda'))
from ml.detector import (ROOT,OUT,MODEL,REPORT,detector,dataset,encode,run,evaluate,
                         mean_ap,K,torch,np,cv2,F,json,time,hashlib)
DEST=OUT/'oriented'
SEED=1751
EPOCHS=100

def transform(im,boxes,angle,flip,scale,dx,dy):
    h,w=im.shape
    M=cv2.getRotationMatrix2D(((w-1)/2,(h-1)/2),angle,scale)
    M[:,2]+=(dx,dy)
    if flip:
        M[0]*=-1
        M[0,2]+=w-1
    view=cv2.warpAffine(im,M,(w,h),borderValue=int(im.mean()))
    out=[]
    for c,x,y,bw,bh in boxes:
        px,py=x*w-.5,y*h-.5
        cx=M[0,0]*px+M[0,1]*py+M[0,2]+.5
        cy=M[1,0]*px+M[1,1]*py+M[1,2]+.5
        rx=(abs(M[0,0])*bw*w+abs(M[0,1])*bh*h)/2
        ry=(abs(M[1,0])*bw*w+abs(M[1,1])*bh*h)/2
        x0,x1=max(0,cx-rx),min(w,cx+rx)
        y0,y1=max(0,cy-ry),min(h,cy+ry)
        if x1>x0 and y1>y0 and (x1-x0)*(y1-y0)>=.5*4*rx*ry:
            out.append([c,(x0+x1)/(2*w),(y0+y1)/(2*h),(x1-x0)/w,(y1-y0)/h])
    return view,out

def augment(im,boxes,index,epoch):
    rng=np.random.default_rng([SEED,index,epoch])
    # Coprime stride visits all 100 angle/flip bins for each image.
    slot=(epoch*37+index*13)%100
    angle=-10+(slot%50+rng.random())*.4
    view,labels=transform(im,boxes,angle,slot>=50,rng.uniform(.93,1.04),
                          rng.uniform(-9,9),rng.uniform(-5,5))
    return view,labels

def save(obj,name):
    tmp=DEST/(name+'.tmp')
    if name.endswith('.json'):tmp.write_text(json.dumps(obj,indent=2))
    else:torch.save(obj,tmp)
    tmp.replace(DEST/name)

def train():
    if not torch.cuda.is_available():raise RuntimeError('CUDA required')
    DEST.mkdir(exist_ok=True)
    torch.manual_seed(SEED)
    torch.cuda.reset_peak_memory_stats()
    x,boxes=dataset('train')
    vx,vg=dataset('validation')
    assert len(x)==1000
    x=x[:,0].numpy()
    sha=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    assert sha==json.loads(REPORT.read_text())['sha256']
    net=detector()
    net.load_state_dict(torch.load(MODEL,map_location='cpu',weights_only=True))
    net.to('cuda',memory_format=torch.channels_last)
    opt=torch.optim.AdamW(net.parameters(),lr=.00025)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,EPOCHS,eta_min=.00001)
    history=[];best=-1;steps=0
    if (DEST/'resume.pt').exists():
        state=torch.load(DEST/'resume.pt',map_location='cpu',weights_only=True)
        assert state['source']==sha
        best_model=state['best_model'];weights=state['model']
        if len(state['history'])==EPOCHS:
            if (DEST/'results.json').exists():return
            report=json.loads((DEST/'progress.json').read_text()) if (DEST/'progress.json').exists() else {}
            report.update(history=state['history'],validation=state['settings'],best_epoch=state['chosen'],best_map50=state['best'])
        net.load_state_dict(state['model'])
        opt.load_state_dict(state['opt'])
        sched.load_state_dict(state['scheduler'])
        history,best,steps=state['history'],state['best'],state['steps']
        chosen,settings=state['chosen'],state['settings']
    meta=dict(gpu=torch.cuda.get_device_name(),cuda=torch.version.cuda,torch=str(torch.__version__),
              originals=1000,target_views=100000,source_sha256=sha,labels=K,batch=8,accumulation=4)
    print(meta,flush=True)
    for epoch in range(len(history),EPOCHS):
        start=time.monotonic()
        torch.manual_seed(SEED+epoch)
        net.train()
        opt.zero_grad(set_to_none=True)
        total=0
        for i,ids in enumerate(np.random.default_rng(SEED+epoch).permutation(1000).reshape(-1,8)):
            views,truth=zip(*(augment(x[j],boxes[j],int(j),epoch) for j in ids))
            a=torch.from_numpy(np.stack(views))[:,None].to('cuda',dtype=torch.float32)
            a=(a-a.mean((2,3),keepdim=True))/a.std((2,3),keepdim=True).clamp_min(1)
            a=a*(.85+.30*torch.rand(8,1,1,1,device='cuda'))
            ind,t=encode(truth)
            n,c,row,col=ind.cuda()
            t=t.cuda()
            out=net(a).view(-1,5,K,32,64)
            logits=out[:,0]
            pos=logits[n,c,row,col]
            neg=F.softplus(logits)*logits.sigmoid().square()
            neg[n,c,row,col]=0
            focal=(neg.sum()+(F.softplus(-pos)*(-pos).sigmoid().square()).sum())/max(len(t),1)
            reg=out[n,1:,c,row,col]
            loss=focal+3*F.smooth_l1_loss(reg,t,beta=.12)
            (loss/min(4,125-(i//4)*4)).backward()
            total+=loss.detach()
            if i==0:
                assert loss.is_cuda and all(p.grad.is_cuda for p in net.parameters())
                meta['gradient_device']=str(net[-1].weight.grad.device)
                if not history:print('Backward pass verified',meta['gradient_device'],flush=True)
            if (i+1)%4==0 or i==124:
                torch.nn.utils.clip_grad_norm_(net.parameters(),5.,error_if_nonfinite=True)
                opt.step();steps+=1
                opt.zero_grad(set_to_none=True)
        sched.step()
        rows=evaluate(run(net,vx),vg)
        score=mean_ap(rows)
        entry=dict(epoch=epoch+1,views=(epoch+1)*len(x),loss=float(total)/125,
                   validation_map50=score,seconds=time.monotonic()-start)
        history.append(entry)
        weights={k:v.detach().cpu() for k,v in net.state_dict().items()}
        if score>best:
            best=score;chosen=epoch+1;settings=rows
        save(dict(model=weights,opt=opt.state_dict(),scheduler=sched.state_dict(),
                  history=history,best=best,chosen=chosen,settings=settings,steps=steps,source=sha,
                  best_model=weights if chosen==epoch+1 else best_model),'resume.pt')
        if chosen==epoch+1:best_model=weights
        meta.update(steps=steps,peak_bytes=torch.cuda.max_memory_allocated())
        report=dict(runtime=meta,best_epoch=chosen,best_map50=best,history=history,validation=settings)
        save(report,'progress.json')
        print(entry,flush=True)
    net.load_state_dict(best_model)
    save(best_model,'detector.pt')
    save(weights,'last.pt')
    for key in ['test','external']:
        images,truth=dataset(key)
        predictions=run(net,images)
        stats=[evaluate(predictions,truth,.5+.05*i,settings) for i in range(10)]
        report[key]=dict(count=len(images),map50=mean_ap(stats[0]),
                         map50_95=float(np.mean([mean_ap(s) for s in stats])),labels=stats[0])
        print(key,report[key]['map50'],report[key]['map50_95'],flush=True)
    report['sha256']=hashlib.sha256((DEST/'detector.pt').read_bytes()).hexdigest()
    save(report,'results.json')
if __name__=='__main__':train()
