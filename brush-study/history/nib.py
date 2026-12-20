from centres import centres
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd, signal
from pathlib import Path
a=np.loadtxt('anchors.txt')
out=[];sheet=Image.new('RGB',(12*96,14*96),'white')
for i in range(6,163):
 x,y,_,ang=[np.interp(i,a[:,0],a[:,j]) for j in range(1,5)]
 x,y=centres.get(i,(x,y))
 im=Image.open('f/c%d.png'%i);rgb=np.array(im,float)
 # neutral grey shaft. Suppress ink and warm hand.
 g=np.clip((210-rgb.mean(2))/57,0,1)*np.clip((32-np.ptp(rgb,axis=2))/21,0,1)
 Y,X=np.mgrid[-80:81,-80:81]; yy,xx=np.mgrid[:200,:200]
 best=(-10,)
 for alpha in np.arange(ang-24,ang+25,4):
  co,si=np.cos(np.deg2rad(alpha)),np.sin(np.deg2rad(alpha))
  u=X*co+Y*si;v=Y*co-X*si
  w=np.minimum(21,2+.315*u)
  cone=(u>=0)&(u<77)&(abs(v)<w)
  bg=(u>=-14)&(u<77)&(abs(v)<np.maximum(10,w+10))&~cone
  kernel=cone/cone.sum()-bg/bg.sum()
  score=signal.fftconvolve(g,kernel[::-1,::-1],mode='same')
  rank=score-0.000030*((xx-90)**2+(yy-90)**2)-.00008*(alpha-ang)**2
  r,c=np.unravel_index(rank.argmax(),rank.shape)
  if rank[r,c]>best[0]:best=(rank[r,c],c,r,alpha,co,si,score[r,c])
 _,c,r,alpha,co,si,conf=best
 u,v=np.mgrid[-12:71,-32:33];coords=[r+u*si+v*co,c+u*co-v*si]
 p=nd.map_coordinates(g,coords,order=1)
 widths=[]
 for k in [5,15,25,40,55]:
  z=p[k+10:k+15].mean(0)>.48
  idx=np.where(~z)[0]; widths.append(min([j for j in idx if j>=32]+[65])-max([j for j in idx if j<=32]+[-1])-1)
 lum=nd.map_coordinates(rgb.mean(2),coords,order=1)
 center=lum[12:55,30:35].mean(1)
 out.append([i,round(x*6)+c-90,round(y*6)+180+r-90,alpha,conf,*widths,center.mean(),np.std(center),np.mean(np.abs(np.diff(center))),np.mean(np.abs(np.diff(lum[25:60],axis=1)))])
 dr=ImageDraw.Draw(im);dr.ellipse((c-6,r-6,c+6,r+6),outline='red',width=2);dr.line((c,r,c+60*co,r+60*si),fill='cyan',width=2)
 f=im.resize((96,96));ImageDraw.Draw(f).text((1,0),str(i),fill='red')
 sheet.paste(f,((i-6)%12*96,(i-6)//12*96))
np.savetxt('nib.csv',out,delimiter=',',fmt='%.5f',header='frame,x_px,y_px,shaft_deg,contrast,w5,w15,w25,w40,w55,luma,luma_sd,axial_change,edge_change')
sheet.save('nibs.jpg',quality=90)
