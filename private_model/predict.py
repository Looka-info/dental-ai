import cv2,json,numpy as np,torch,sys
from pathlib import Path
from torch import nn
from safetensors.torch import load_file
base=Path(__file__).parent
cfg=json.loads((base/'config.json').read_text())
LABELS=cfg['labels']
K=len(LABELS)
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
def normal(x):
    return (x-x.mean((2,3),keepdim=True))/x.std((2,3),keepdim=True).clamp_min(1.)
def detector():
    body=network()
    body[-1]=nn.Conv2d(64,5*K,1)
    nn.init.constant_(body[-1].bias[:K],-4)
    nn.init.zeros_(body[-1].bias[K:])
    return body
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

@torch.inference_mode()
def predict(path):
    image=cv2.imread(str(path),0)
    if image is None or image.shape[1]<1.5*image.shape[0]:
        raise ValueError('Use a de-identified adult panoramic X-ray')
    model=detector()
    model.load_state_dict(load_file(base/'model.safetensors'))
    a=cv2.resize(image,(512,256),interpolation=cv2.INTER_AREA)
    boxes=[]
    for c,s,x,y,w,h in decode(model.eval()(normal(torch.from_numpy(a)[None,None].float())))[0]:
        name=LABELS[int(c)]
        if s<cfg['thresholds'].get(name,2):continue
        x1,y1=max(x,0),max(y,0)
        x2,y2=min(1,x+w),min(1,y+h)
        if x2>x1 and y2>y1:boxes.append(dict(label=name,score=round(s,3),x=x1,y=y1,w=x2-x1,h=y2-y1))
    return boxes
if __name__=='__main__':print(json.dumps(predict(sys.argv[1]),indent=2))
