"""Fetch and verify the original Zenodo release. Keep images local."""
from pathlib import Path
import concurrent.futures as cf, hashlib, subprocess, shutil, time
url='https://zenodo.org/api/records/15487430/files/panoramic_radiography_yolo_dataset_14_classes.zip/content'
size=1397393531
step=32*1024**2
base=Path('data/ranges')
def chunk(i):
    p=base/str(i)
    end=min(i+step,size)-1
    for attempt in range(4):
        if p.exists() and p.stat().st_size==end-i+1:return p
        subprocess.run(['curl','-fsSL','--max-time','300','--max-filesize',str(step),'-r',f'{i}-{end}',url,'-o',str(p)])
        if p.exists() and p.stat().st_size==end-i+1:return p
        time.sleep(10*(attempt+1))
    raise RuntimeError(i)
def verify(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'md5').hexdigest()=='18d5acaea021f4f3b05b76e9a27fbd42'
if __name__=='__main__':
    base.mkdir(parents=True,exist_ok=True)
    with cf.ThreadPoolExecutor(6) as pool,open('data/dental.zip','wb') as out:
        for p in pool.map(chunk,range(0,size,step)):
            with p.open('rb') as f:shutil.copyfileobj(f,out)
            print(out.tell(),flush=True)
    if not verify('data/dental.zip'):raise ValueError('Zenodo checksum mismatch')
    print('Verified')
