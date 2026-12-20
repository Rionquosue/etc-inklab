from PIL import Image,ImageDraw
import sys
a,b=map(int,sys.argv[1:])
im=Image.new('RGB',(8*180,180*((b-a+7)//8)))
for i in range(a,b):
 f=Image.open('work/f/%03d.png'%i).crop((0,30,180,210));ImageDraw.Draw(f).text((1,1),str(i),fill='red');im.paste(f,((i-a)%8*180,(i-a)//8*180))
im.save('work/s.jpg',quality=92)
