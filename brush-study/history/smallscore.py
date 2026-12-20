from PIL import Image
from pathlib import Path
import numpy as np,json
def read(f):return np.array(Image.open(f).convert('L').resize((500,500),Image.Resampling.BOX))
target=read('original/target_mask.png')>127
v=read('original/exclude.png')<=127
t=read('original/target_rgb.png')<175
box=np.zeros_like(v);box[368:412,130:188]=True
print('reference tail',int((t&box).sum()))
scores={}
for f in Path('.').glob('small_*/lab_*.ppm'):
 im=Image.open(f);r,g,b=np.array(im).astype(int).transpose(2,0,1)
 z=(g-r>12)&(g-b>28)&(g<225)
 ink=read(f)<175
 key=f.parent.name
 scores[key]=dict(iou=float((z&v&target).sum()/(v&(z|target)).sum()),tail_iou=float((t&ink&box).sum()/((t|ink)&box).sum()))
 im.save(key+'.png')
print(scores)
json.dump(scores,open('small_scores.json','w'),indent=2)
