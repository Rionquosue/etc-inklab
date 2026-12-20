from PIL import Image,ImageDraw,ImageFont
import numpy as np,subprocess,json,os
F=np.loadtxt('nib.csv',delimiter=',');a=np.loadtxt('estimates.csv',delimiter=',')
ts=[float(s.split(',')[0]) for s in open('pts') if s.strip()]
P=subprocess.Popen(['ffmpeg','-loglevel','error','-i',os.path.expanduser('~/Documents/etc-inklab/video/vid.mp4'),'-frames:v','163','-vsync','0','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
O=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1280x800 -framerate 10 -i - -c:v libx264 -threads 2 -preset veryfast -crf 17 -pix_fmt yuv420p -movflags +faststart ../outputs/pen-study.mp4'.split(),stdin=subprocess.PIPE)
green='#14644b';orange='#b55022';dark='#182e2b';grey='#536964'
fonts={}
def put(x,y,s,size=22,col=dark):
 if size not in fonts:fonts[size]=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-Bold.ttf',size)
 d.text((x,y),s,fill=col,font=fonts[size])
old=json.load(open('original/strokes2k.json'))['strokes']
new=json.load(open('guided.json'))['strokes']
for i in range(163):
 raw=P.stdout.read(1452*1080*3)
 if i<6:continue
 im=Image.new('RGB',(1280,800),'#f9f8f4');d=ImageDraw.Draw(im)
 frame=Image.frombytes('RGB',(1080,1452),raw).resize((540,726));im.paste(frame,(24,36))
 row=F[i-6]; valid=row[4]>=.5
 if valid:
  x,y=24+row[1]/2,36+row[2]/2
  d.ellipse((x-10,y-10,x+10,y+10),outline='#ff583b',width=3)
 put(600,38,'Pen motion   /   Procreate',35)
 put(600,92,'%.3f s     •     Frame %03d     •     ⅓ speed'%(ts[i],i),23,grey)
 c=Image.open('f/c%d.png'%i);im.paste(c.resize((250,250)),(600,152))
 put(878,156,'Projected shaft direction',22)
 put(878,192,('%.1f°'%row[3]) if valid else 'Unavailable',30)
 put(878,248,'Clockwise from screen right',19,grey)
 put(878,300,'Apparent nib width',22)
 put(878,337,('%d px at 25 px from tip'%row[7]) if valid else 'Unavailable',22)
 r=a[a[:,0]==i]
 for ix,(label,col,j) in enumerate([('Nib-only network',orange,9),('Ink-guided pressure',green,10)]):
  yy=442+ix*91
  p=r[0,j] if len(r) else np.nan
  put(600,yy,label,23,col);put(1130,yy,'%.3f'%p if np.isfinite(p) else '—',23,col)
  d.rounded_rectangle((600,yy+39,1210,yy+53),6,fill='#dce1de')
  if np.isfinite(p):d.rounded_rectangle((600,yy+39,600+610*p,yy+53),6,fill=col)
 put(600,650,'Pressure is estimated from 0 to 1.',22)
 put(600,690,'A dash marks a gap or an unusable tip observation.',20,grey)
 put(600,728,'The red circle tracks the visible nib. No force data is recorded.',19,grey)
 O.stdin.write(im.tobytes())
O.stdin.close();assert O.wait()==P.wait()==0
