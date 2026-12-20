import numpy as np,json
from PIL import Image,ImageFont,ImageDraw
from scipy.ndimage import distance_transform_edt
from pathlib import Path
paper=np.array(Image.open('rice-paper.png'),np.float32)
height=np.array(Image.open('rice-height.png'),np.float32)/65535
def read(p):return np.array(Image.open('original/'+p+'.png').convert('L'))
target=read('target_mask')>0
valid=read('exclude')==0
interior=(distance_transform_edt(target)>10)&valid
edge=(distance_transform_edt(~target)<=10)&~target&valid
board=Image.new('RGB',(1860,1540),'#f9f8f4');d=ImageDraw.Draw(board)
def put(x,y,s,size=24,c='#182e2b'):
 d.text((x,y),s,font=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-Bold.ttf',size),fill=c)
put(45,30,'Rice paper   /   Ink + shaft angle',46)
put(47,103,'Same pen samples and paper in every ETC render. The close-ups show the same brush crossing at native resolution.',25,'#536964')
metrics={}
for i,(k,title,settings) in enumerate([('angle','01   Selected baseline','Density 35    ·    Spread 30    ·    Absorbency 50'),('pigment','02   More pigment','Density 52    ·    Spread 30    ·    Absorbency 50'),('capillary','03   More capillary flow','Density 35    ·    Spread 50    ·    Absorbency 65'),('combined','04   Pigment + flow','Density 52    ·    Spread 50    ·    Absorbency 65'),('tooth','05   Stronger grain','Same as 04 with finer grain and more granulation'),('reference','06   Source frame','Original footage, including the printed panel')]):
 x=45+(i%3)*602;y=168+(i//3)*678
 put(x,y,title,30);put(x,y+46,settings,20,'#536964')
 if k=='reference':im=Image.open('original/target_rgb.png').convert('RGB')
 else:
  a=np.fromfile('wet_'+k+'.rgba','uint8').reshape(2000,2000,4)
  alpha=a[:,:,3:]/np.float32(255)
  rgb=a[:,:,:3]*alpha+paper*(1-alpha)
  im=Image.fromarray(rgb.round().astype('uint8'));im.save('rice_'+k+'.png')
  b=json.load(open('brush.json' if k=='angle' else k+'/brush.json'));b['tipAngleFrom']='tilt'
  json.dump([dict(command='paint.stroke',params=dict(b,points=s)) for s in json.load(open('guided_etc.json'))],open(k+'_commands.json','w'))
  z=alpha[:,:,0]
  metrics[k]={'interior_alpha':float(z[interior].mean()),'outside_alpha_10px':float(z[edge].mean()),'alpha_mass':float(z.sum())}
 board.paste(im.crop((400,355,1640,1710)).resize((390,426)),(x+65,y+85))
 board.paste(im.crop((602,852,1162,982)),(x,y+518))
board.save('../outputs/paper-study.jpg',quality=95)
json.dump(metrics,open('paper_metrics.json','w'),indent=2);print(metrics)
