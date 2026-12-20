import numpy as np,json
from pathlib import Path
from PIL import Image
L=Path.home()/'Documents/etc-inklab'
a=np.loadtxt('estimates.csv',delimiter=',');a=a[a[:,7]>0]
def load(im):return np.array(Image.open(im).resize((180,242)),float)
f=np.stack([load('f/%03d.png'%i) for i in range(166)])
offset=[]
for i in range(6,162):
 z=load(L/('video/all/f_%03d.png'%(i+1)))
 off=np.argmin(abs(f[i-4:i+5]-z).mean((1,2,3)))-4;offset.append(off)
print('source index minus extracted index',np.unique(offset,return_counts=True))
for key in ['original/strokes2k','guided']:
 S=json.load(open(key+'.json'))['strokes']
 print(key)
 for lag in [-2,-1,0,1,2,3]:
  err=[]
  for r in a:
   t=(r[1]-.241667)*1000+lag*1000/30
   tip=r[3:5]*2000/1452+[256.198347,0]
   d=[]
   for s in S:
    p=np.array(s)
    if p[0,3]-1<=t<=p[-1,3]+1:
     q=[np.interp(t,p[:,3],c) for c in p.T[:2]]
     d.append(np.linalg.norm(q-tip)*1452/2000)
   if d:err.append(min(d))
  print(lag,len(err),np.percentile(err,[50,90]).round(1))
