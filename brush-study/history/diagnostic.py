from PIL import Image,ImageDraw,ImageFont
import numpy as np
a=np.loadtxt('estimates.csv',delimiter=',');n=np.loadtxt('nib.csv',delimiter=',')
im=Image.new('RGB',(1520,935),'#f9f8f4');d=ImageDraw.Draw(im)
dark='#182e2b';green='#14644b';orange='#b55022';grey='#5b6864'
def put(x,y,s,size=22,colour=dark,bold=False):
 font=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+('Bold' if bold else 'Regular')+'.ttf',size)
 d.text((x,y),s,fill=colour,font=font)
put(60,38,'The nib and the ink tell different stories',44,dark,True)
put(60,101,'Final flourish  /  Original frame crops and normalized replay pressure',26,grey)
for j,frame in enumerate([148,150,151,154,157,158]):
 r=a[a[:,0]==frame][0];x=60+236*j
 c=Image.open('f/c%d.png'%frame);im.paste(c.resize((216,216)),(x,166))
 put(x,397,'%.3f s'%r[1],24,dark,True)
 put(x,434,'Nib   %.2f'%r[9],22,orange,True)
 put(x,466,'Ink   %.2f'%r[10],22,green,True)
put(60,545,'Nib-only network',23,orange,True);put(305,545,'Ink-guided reconstruction',23,green,True)
x0=109;x1=1435
tx=lambda t:x0+(x1-x0)*(t-4.95)/.50
ty=lambda y:820-y*330
for val in [0,.2,.4,.6]:
 yy=ty(val);d.line((x0,yy,x1,yy),'#d8dcd7',2);put(57,yy-12,'%.1f'%val,19,grey)
for t in np.arange(5,5.46,.1):put(tx(t)-22,834,'%.1f s'%t,19,grey)
for col,colour in [(9,orange),(10,green)]:
 ps=[(tx(r[1]),ty(r[col])) for r in a if r[1]>=4.95 and np.isfinite(r[col])]
 d.line(ps,fill=colour,width=5)
 for x,y in ps:d.ellipse((x-5,y-5,x+5,y+5),fill=colour)
put(60,883,'No force telemetry. The orange line stops when the tip leaves the crop. The green line follows the visible taper.',21,grey)
im.save('../outputs/nib-pressure.png')
