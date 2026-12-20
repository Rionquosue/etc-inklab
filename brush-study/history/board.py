from PIL import Image,ImageDraw,ImageFont
import numpy as np
im=Image.new('RGB',(1820,1230),'#f9f8f4');d=ImageDraw.Draw(im)
def put(x,y,s,n=24,c='#182e2b'):
 d.text((x,y),s,font=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-Bold.ttf',n),fill=c)
put(50,30,'Ink + shaft angle   /   Wet crossings',46)
put(50,100,'The same motion and brush geometry in both tests. The second keeps the paper wet across strokes.',25,'#536964')
for i,(path,name) in enumerate([('runs/drydown.png','01   Settle after each stroke'),('runs/wick.png','02   Shared wet cells'),('original/target_rgb.png','03   Procreate reference')]):
 x=50+i*586;img=Image.open(path).convert('RGB')
 put(x,172,name,29);im.paste(img.crop((430,360,1630,1690)).resize((546,605)),(x,234))
 im.paste(img.crop((560,783,1106,1063)),(x,871))
put(50,1173,'Detail at native resolution. The reference includes the original paper, printed design and camera capture.',23,'#536964')
im.save('../outputs/wet-crossings.jpg',quality=96)
