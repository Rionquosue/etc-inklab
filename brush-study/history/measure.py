import json,numpy as np
from pathlib import Path
from PIL import Image
from scipy.ndimage import distance_transform_edt
L=Path.home()/'Documents/etc-inklab/match'
target=np.array(Image.open(L/'target_mask.png'))>0
valid=np.array(Image.open(L/'exclude.png'))==0
target &= valid
yy,xx=np.mgrid[0:2000,0:2000]
tail=(yy>=1470)&(xx<750)&(xx>=520)&(yy<1650)&valid
ref=(np.asarray(Image.open(L/'target_rgb.png').convert('L'))<175)&tail
results=[]
def measure(name,im):
 r,g,b=im.astype('int16').transpose(2,0,1)
 m=(g-r>12)&(g-b>28)&(g<225)&valid
 inter=(m&target).sum()
 d=dict(name=name,iou=inter/(m|target).sum(),precision=inter/m.sum(),recall=inter/target.sum(),tail_recall=((np.asarray(Image.fromarray(im).convert('L'))<175)&ref).sum()/ref.sum(),tail_iou=((np.asarray(Image.fromarray(im).convert('L'))<175)&ref).sum()/(((np.asarray(Image.fromarray(im).convert('L'))<175)&tail)|ref).sum())
 print(name,*[round(float(v),4) for v in list(d.values())[1:]])
 results.append(d)
 Image.fromarray(im).save(name+'.png')
print('tail px',int((target&tail).sum()),int(ref.sum()))
for f in sorted(Path('.').glob('*.rgba')):
 if f.stat().st_size!=16000000:continue
 a=np.fromfile(f,'uint8').reshape(2000,2000,4)
 im=(a[:,:,:3]*(a[:,:,3:]/255.)+np.array([227,223,221])*(1-a[:,:,3:]/255.)).round().astype('uint8')
 measure(f.stem,im)
for f in sorted(Path('.').glob('*/lab_*.ppm')):
 measure(f.stem,np.asarray(Image.open(f)))
for k in ['m2','m5']:measure('prior_'+k,np.asarray(Image.open(L/('lab_'+k+'.png'))))
json.dump(results,open('spatial.json','w'),indent=2)
