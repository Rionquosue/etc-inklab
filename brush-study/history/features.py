exec(open('infer.py').read().split('pred=np.zeros')[0])
from scipy.stats import spearmanr
from scipy.ndimage import map_coordinates
from centres import centres
a=np.loadtxt('anchors.txt')
# Sample aligned, fixed-size cross sections and look for the nib/shaft joint
labels=y.copy();stats=[];can=Image.new('RGB',(10*124,16*64),'#dddddd')
for i,row in enumerate(D):
 frame=int(row[0]);angle=row[3]
 x,y=[np.interp(frame,a[:,0],a[:,j]) for j in [1,2]]
 x,y=centres.get(frame,(x,y));c=row[1]-round(x*6)+90;r=row[2]-round(y*6)-180+90
 co,si=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
 u,v=np.meshgrid(np.arange(-14,110),np.arange(-32,32))
 coords=[r+u*si+v*co,c+u*co-v*si]
 im=np.array(Image.open('f/c%d.png'%frame),float)
 rgb=np.stack([map_coordinates(k,coords,order=1,cval=250) for k in im.transpose(2,0,1)],2)
 can.paste(Image.fromarray(rgb.astype('uint8')),((i%10)*124,i//10*64))
 z=rgb[28:37,:,1].mean(0)
 valley=.5*(z[22:54]+z[30:62])-z[26:58]
 j=np.argmax(valley)
 stats.append([j+12,valley[j],np.std(z[21:44]),np.mean(z[21:44]),np.mean(abs(np.diff(z[21:44])))])
can.save('aligned.jpg',quality=92)
extra=np.array(stats)
np.savetxt('joint.csv',np.c_[F,extra],fmt='%.4f',delimiter=',',header='frame,candidate_joint_px,joint_contrast,centre_sd,centre_luma,centre_change')
print('joint contrast > 12',sum(keep&(extra[:,1]>12)))
y=labels
for col in [2,3,4]:print(col,spearmanr(D[keep,5+col],y[keep]).statistic)
X0=X.copy()
for name,X in [('cone',X0),('seam',np.c_[extra,np.gradient(extra,axis=0)]),('both',np.c_[extra,np.gradient(extra,axis=0),X0])]:
 for lag in [0,1,2]:
  Y=y.copy()
  # compare nib at frame f with ink width at f+lag within the same path
  filt=keep&(np.roll(group,-lag)==group)
  if lag:filt[-lag:]=False
  y=np.roll(y,-lag)
  pred=np.zeros(len(D));base=pred.copy()
  for j in range(len(A)):
   train=filt&(group!=j);test=group==j;pred[test]=model(train)[0][test];base[test]=y[train].mean()
  print(name,lag,filt.sum(),*[round(float(np.mean(abs(v[filt]-y[filt]))),4) for v in [base,pred]])
  y=Y
