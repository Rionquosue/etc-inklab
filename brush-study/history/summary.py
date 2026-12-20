from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import numpy as np,json
bg=np.array(Image.open('rice-paper.png'),np.float32)
v=np.array(Image.open('original/exclude.png'))==0;target=np.array(Image.open('original/target_mask.png'))>0
l=np.array(Image.open('original/target_lum.png').convert('L'))/255
m=v&target;report={}
for k in ['angle','pigment','capillary','combined','tooth','variable']:
 im=np.fromfile('wet_'+k+'.rgba',np.uint8).reshape(2000,2000,4)
 z=im[:,:,3:]/np.float32(255)
 rgb=im[:,:,:3]*z+bg*(1-z)
 a=Image.fromarray(rgb.round().astype('uint8'))
 if k=='variable':a.save('../outputs/ink-on-rice-paper.png')
 lum=np.asarray(a.convert('L'))/np.asarray(Image.fromarray(bg.astype('uint8')).convert('L'))
 report[k]=dict(interior_luma_MAE=float(np.abs(lum[m]-l[m]).mean()),median=float(np.median(lum[m])),video_median=float(np.median(l[m])))
print(report);json.dump(report,open('tone.json','w'),indent=2)
