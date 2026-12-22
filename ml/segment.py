"""Binary mask experiment. Uses paired images and masks only."""
import argparse,csv,hashlib,json
from pathlib import Path
import cv2,numpy as np

def prepare(path):
    groups={'train':[],'val':[],'test':[]}
    seen={}
    for r in csv.DictReader(open(path,encoding='utf-8-sig')):
        pid=r['patient'].strip()
        if not pid:raise ValueError('patient group required')
        bucket=int(hashlib.sha256(pid.encode()).hexdigest(),16)%10
        split='train' if bucket<7 else 'val' if bucket<9 else 'test'
        digest=hashlib.sha256(Path(r['image']).read_bytes()).hexdigest()
        if seen.setdefault(digest,split)!=split:raise ValueError('Image leakage')
        groups[split].append(r)
    if not all(groups.values()):raise ValueError('Need patients in all splits')
    Path('split.json').write_text(json.dumps(groups,indent=2))

def read(path,mask=False):
    a=cv2.imread(path,0)
    if a is None:raise ValueError(path)
    a=cv2.resize(a,(384,256),interpolation=cv2.INTER_NEAREST if mask else cv2.INTER_AREA)
    return (a>0).astype('float32') if mask else cv2.createCLAHE(2).apply(a).astype('float32')/255

def run(args):
    if args.mode=='prepare':return prepare(args.source)
    import torch
    from torch import nn
    torch.manual_seed(7)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    net=nn.Sequential(nn.Conv2d(1,16,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),
        nn.Conv2d(16,32,3,padding=1),nn.ReLU(),nn.Conv2d(32,32,3,padding=2,dilation=2),nn.ReLU(),
        nn.ConvTranspose2d(32,16,2,stride=2),nn.ReLU(),nn.Conv2d(16,1,1)).to(device)
    def tensor(path,m=False):return torch.tensor(read(path,m),device=device)[None,None]
    if args.mode!='train':
        net.load_state_dict(torch.load(args.weights,map_location=device,weights_only=True))
        net.eval()
    if args.mode=='infer':
        with torch.no_grad():score=net(tensor(args.source)).sigmoid().cpu().numpy().squeeze()
        np.save('uncalibrated.npy',score)
        cv2.imwrite('mask.png',np.uint8(score>.5)*255)
        return
    data=json.loads(Path(args.source).read_text())
    groups=[set(r['patient'] for r in data[k]) for k in ('train','val','test')]
    if len(set.union(*groups))!=sum(map(len,groups)):raise ValueError('Patient leakage')
    @torch.no_grad()
    def evaluate(split):
        net.eval()
        tp=fp=fn=0
        for r in data[split]:
            pred=net(tensor(r['image']))>0
            y=tensor(r['mask'],True)>0
            tp+=int((pred&y).sum())
            fp+=int((pred&~y).sum())
            fn+=int((~pred&y).sum())
        return {k:n/max(d,1) for k,n,d in [('dice',2*tp,2*tp+fp+fn),('iou',tp,tp+fp+fn),('precision',tp,tp+fp),('recall',tp,tp+fn)]}
    if args.mode=='evaluate':return print(evaluate('test'))
    opt=torch.optim.Adam(net.parameters(),lr=.001)
    best=-1
    for epoch in range(args.epochs):
        net.train()
        for r in data['train']:
            opt.zero_grad()
            loss=nn.functional.binary_cross_entropy_with_logits(net(tensor(r['image'])),tensor(r['mask'],True))
            loss.backward()
            opt.step()
        stats=evaluate('val')
        print(json.dumps(dict(epoch=epoch,**stats)))
        if stats['dice']>best:
            best=stats['dice']
            torch.save(net.state_dict(),args.weights)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['prepare','train','infer','evaluate'])
    p.add_argument('source')
    p.add_argument('--epochs',type=int,default=15)
    p.add_argument('--weights',default='binary.pt')
    run(p.parse_args())
