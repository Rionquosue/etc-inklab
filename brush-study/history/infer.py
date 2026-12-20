from pathlib import Path
import numpy as np,json
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d,distance_transform_edt,map_coordinates
from PIL import Image
L=Path.home()/'Documents/etc-inklab'
A=[np.loadtxt(s.splitlines()) for s in Path('anchors.txt').read_text().strip().split('\n\n')]
pts=np.array([float(l.split(',')[0]) for l in open('pts') if l.strip()])
D=np.loadtxt('nib.csv',delimiter=','); F=D[:,0].astype(int)
valid=(D[:,4]>=.5)&(F<159)
group=np.full(len(D),-1); y=np.zeros(len(D))
for j,a in enumerate(A):
 ix=(F>=a[0,0])&(F<=a[-1,0]);group[ix]=j;y[ix]=np.interp(F[ix],a[:,0],a[:,3])/12.8
# Framewise appearance plus temporal differences. The targets are hand-annotated brush widths, never force labels.
X=D[:,5:].copy();X[:,:5]=X[:,:5].clip(0)
for c in X.T:c[~valid]=np.interp(F[~valid],F[valid],c[valid])
X=np.c_[X,np.gradient(X,axis=0)]
keep=valid&(group>=0)
def model(train):
 mu=X[train].mean(0);sd=X[train].std(0)+1e-5
 z=np.clip((X-mu)/sd,-3,3)
 rng=np.random.default_rng(121);w=rng.normal(0,.1,(z.shape[1],6));b=np.zeros(6);v=rng.normal(0,.1,6);d=y[train].mean()
 for _ in range(450):
  h=np.tanh(z[train]@w+b);e=(h@v+d-y[train])/train.sum();u=e[:,None]*v*(1-h*h)
  w-=.12*(z[train].T@u+.035*w);v-=.12*(h.T@e+.035*v);b-=.12*u.sum(0);d-=.12*e.sum()
 return np.clip(np.tanh(z@w+b)@v+d,.01,1),dict(mu=mu,sd=sd,w=w,b=b,v=v,d=d)
pred=np.zeros(len(D));base=pred.copy()
for j in range(len(A)):
 train=keep&(group!=j);test=group==j;pred[test]=model(train)[0][test];base[test]=y[train].mean()
np.savez('network.npz',**model(keep)[1])
for key,v in [('mean',base),('tip',pred)]:
 print(key,keep.sum(),np.mean(abs(v[keep]-y[keep])),np.corrcoef(v[keep],y[keep])[0,1])
print('w25',np.percentile(X[keep,2],[10,50,90]))
mask=np.asarray(Image.open(L/'match/target_mask.png'))>0
dt=distance_transform_edt(mask)
k=2000/242;ox=(2000-180*k)/2
W=105.679
out={s:[] for s in ['tip','guided','manual','flat']}; ot={s:[] for s in out}
rows=[]
for j,a in enumerate(A):
 idx=np.where(group==j)[0];f=F[idx];t=(pts[f]-pts[6])*1000
 tm=np.linspace(t[0],t[-1],round((t[-1]-t[0])/5)+1)
 xy=PchipInterpolator(pts[a[:,0].astype(int)]*1000-pts[6]*1000,a[:,1:3],axis=0)(np.clip(tm,t[0],t[-1]))*k+[ox,30*k]
 ap=PchipInterpolator(f,y[idx])(np.interp(tm,t,f)).clip(.01,1)
 good=idx[valid[idx]]
 ang=np.interp(tm,t,np.where(valid[idx],D[idx,3],np.interp(f,a[:,0],a[:,4])))
 ang=gaussian_filter1d(ang,2)
 tip=np.interp(tm,(pts[F[good]]-pts[6])*1000,pred[good])
 # Refine the path along its local normal, restricting displacement at crossings.
 tangent=np.gradient(xy,axis=0);norm=np.c_[-tangent[:,1],tangent[:,0]]/np.maximum(.0001,np.linalg.norm(tangent,axis=1)[:,None])
 offsets=np.arange(-24,25);grid=xy[:,None,:]+norm[:,None,:]*offsets[None,:,None]
 rad=map_coordinates(dt,grid[:,:,::-1].transpose(2,0,1),order=1)
 best=np.argmax(np.minimum(rad,ap[:,None]*W*.65+4)-.024*offsets**2,axis=1)
 xy+=norm*gaussian_filter1d(offsets[best].astype(float),1.4)[:,None]
 local=2*map_coordinates(dt,xy[:,::-1].T,order=1)/W
 guided=np.clip(.35*ap+.65*np.clip(local,.5*ap,1.55*ap+.025),.01,1)
 # Unit direction scaled to a conventional 45-degree inclination, not measured altitude.
 pose=45*np.c_[np.cos(np.deg2rad(ang)),np.sin(np.deg2rad(ang))]
 for key,p in dict(tip=tip,guided=guided,manual=ap,flat=np.full(len(tm),np.mean(y[keep]))).items():
  out[key].append(np.c_[xy,p*W,tm].round(5).tolist())
  ot[key].append(np.c_[xy,p,tm,pose].round(6).tolist())
 for ii in idx:
  i=F[ii];ms=(pts[i]-pts[6])*1000
  rows.append([i,pts[i],j,*D[ii,1:5],int(valid[ii]),y[ii],pred[ii] if valid[ii] else np.nan,np.interp(ms,tm,guided),*np.array([np.interp(ms,tm,c) for c in xy.T])])
for key in out:
 json.dump(dict(strokes=out[key],width_max=W,size=2000),open(key+'.json','w'))
 json.dump(ot[key],open(key+'_etc.json','w'))
np.savetxt('estimates.csv',rows,fmt='%.6f',delimiter=',',header='frame,source_s,path_id,tip_x_px,tip_y_px,shaft_angle_deg,contrast,tip_valid,manual_width_pressure,heldout_tip_pressure,guided_pressure,etc_x,etc_y')
