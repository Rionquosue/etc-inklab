from centres import centres
from PIL import Image,ImageDraw
import numpy as np,subprocess
a=np.loadtxt('work/anchors.txt')
im=Image.new('RGB',(1200,1200))
p=subprocess.Popen('ffmpeg -loglevel error -i ~/Documents/etc-inklab/video/vid.mp4 -frames:v 164 -pix_fmt rgb24 -f rawvideo -'.split()[:4]+[__import__('os').path.expanduser('~/Documents/etc-inklab/video/vid.mp4')]+['-frames:v','164','-vsync','0','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
for i in range(164):
 f=np.frombuffer(p.stdout.read(1452*1080*3),np.uint8).reshape(1452,1080,3)
 if i<6: continue
 x,y=[int(round(6*np.interp(i,a[:,0],a[:,j]))) for j in [1,2]];y+=180
 if i in centres:x,y=centres[i][0]*6,centres[i][1]*6+180
 c=Image.fromarray(f[y-90:y+110,x-90:x+110]);c.save('work/f/c%d.png'%i)
 if i in (7,9,19,32,37,44,56,60,85,116,146,148,150,154,157,159):
  ImageDraw.Draw(c).text((2,2),str(i),fill='red');im.paste(c,((len([j for j in (7,9,19,32,37,44,56,60,85,116,146,148,150,154,157,159) if j<i])%4)*200,(len([j for j in (7,9,19,32,37,44,56,60,85,116,146,148,150,154,157,159) if j<i])//4)*200))
im.crop((0,0,800,800)).save('work/c.png')
