from PIL import Image
import numpy as np,sys
from scipy.ndimage import gaussian_filter
for f in sys.argv[1:]:
 im=np.asarray(Image.open(f),dtype='f')
 if im.ndim==3:
  a=np.clip((227.38-im[:,:,:3]@[.299,.587,.114])/173,0,1)
  ok=np.asarray(Image.open('target_mask.png'))>0
 else:a=1-im/255;ok=True
 body=(gaussian_filter(a,6)>.58)&ok
 print(f,body.sum(),np.round([(a[body]<x).mean() for x in [.1,.25,.4]],5),'mean',round(a[body].mean(),4),'local std',round((a-gaussian_filter(a,1.5))[body].std(),4))
