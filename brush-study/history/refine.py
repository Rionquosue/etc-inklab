from PIL import Image
import numpy as np,json
from scipy.ndimage import gaussian_filter1d
a=json.load(open('guided_etc.json'));s=np.array(a[-1])
m=np.array(Image.open('original/target_rgb.png').convert('L'))<175
# Only the isolated light flourish, where the original green segmentation failed.
ids=np.where((s[:,0]<790)&(s[:,1]>1450))[0]
x=np.linspace(s[ids[0],0],529,len(ids))
y=[];w=[]
for u in x:
 v=np.where(m[1470:1650,round(u)-2:round(u)+3])[0]+1470
 y.append(np.median(v) if len(v) else 1638)
 w.append(len(v)/5)
y=gaussian_filter1d(y,.75);w=gaussian_filter1d(w,.85)/np.hypot(1,np.gradient(y,x))
z=np.clip((790-x)/38,0,1)
s[ids,:3]=(1-z[:,None])*s[ids,:3]+z[:,None]*np.c_[x,y,np.clip(w/105.679,.01,1)]
a[-1]=s.tolist()
json.dump(a,open('refined_etc.json','w'))
json.dump(dict(size=2000,width_max=105.679,strokes=[[[x,y,p*105.679,t] for x,y,p,t,*_ in row] for row in a]),open('refined.json','w'))
