from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
import json,sys
features='contrast fine mid large corr1 corr4 corr12 dark light direction'.split()
def stats(z):
 z=z.astype(float)
 t=z-gf(z,18);t=t[12:-12,12:-12];s=t.std();t=t/s
 a=gf(t,1);b=gf(t,4);c=gf(t,10)
 corr=lambda i:np.mean([np.mean(t[:-i]*t[i:]),np.mean(t[:,:-i]*t[:,i:])])
 u,v=np.gradient(a);d=np.hypot(np.mean(u*u-v*v),2*np.mean(u*v))/np.mean(u*u+v*v)
 return np.array([s,(t-a).std(),(a-b).std(),(b-c).std(),corr(1),corr(4),corr(12),-np.percentile(t,.5),np.percentile(t,99.5),d])
def sample(im):
 return np.median([stats(im[y:y+256,x:x+256]) for y in (100,716,1350) for x in (100,716,1350)],axis=0)

scales=np.array([4,.25,.25,.2,.35,.3,.25,1.6,1.6,.25])
if __name__=='__main__':
 refs=json.loads(Path(__file__).with_name('references.json').read_text())
 refs+=json.loads(Path(__file__).with_name('cold-press-references.json').read_text())
 for f in sys.argv[1:]:
  x=sample(np.asarray(Image.open(f).convert('RGB')).mean(2))
  print(f,dict(zip(features,x.round(4).tolist())))
  for family in ('xuan','yunlong','cotton','fine','felt'):
   rows=[np.array([r['measurements'][k] for k in features]) for r in refs if r['family']==family]
   print(family,'mean distance',round(float(np.mean(np.abs(np.array(rows)-x)/scales)),5))
