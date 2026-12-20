import numpy as np
from scipy.ndimage import distance_transform_edt
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
def raw(k):return np.fromfile('t8/middle.'+k,np.uint8).reshape(2000,2000)>0
a=raw('contact');r=raw('reach');dist=distance_transform_edt(~a)
print(a.sum(),r.sum(),np.percentile(dist[r&~a],[50,90,95,99,100]))
print('outside',[(i,int(((dist>i)&r).sum())) for i in range(1,7)])
for t in [16,32]:assert Path('t8/middle.f32').read_bytes()==Path('t%d/middle.f32'%t).read_bytes()
p=np.array(Image.open('rice-paper.png'),np.float32)
g=np.fromfile('paper.bin','<f4').reshape(2000,2000);m=np.fromfile('t8/middle.f32','<f4').reshape(g.shape)
alpha=1-np.exp(-2.55*m*np.clip(1+1.12*(g-.5),.3,1.6))
mid=Image.fromarray((p+(np.array([41,71,3],np.float32)-p)*alpha[:,:,None]).round().astype('uint8'));mid.save('../../outputs/balanced-ink.png')
board=Image.new('RGB',(1800,1160),'#f9f8f4');d=ImageDraw.Draw(board)
def put(x,y,t,n=24):d.text((x,y),t,font=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-Bold.ttf',n),fill='#182e2b')
put(40,24,'How much should overlapping strokes blend?',43)
for i,(im,name) in enumerate([(Image.open('../runs/drydown.png'),'Settled between strokes'),(mid,'Balanced wet ink'),(Image.open('../runs/wick.png'),'Fully wet overlap')]):
 x=40+i*585;put(x,111,name,30);board.paste(im.crop((435,360,1635,1690)).resize((546,605)),(x,174));board.paste(im.crop((560,783,1106,1063)),(x,808))
 print(name,np.asarray(im.convert('L'))[a].mean())
put(40,1104,'The same pen motion, paper and shaft angle in all three runs. Detail shown at native resolution.',23)
board.save('../../outputs/blend-comparison.jpg',quality=96)
