import json,numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
S=json.load(open('guided_etc.json'));M=np.array(Image.open('original/target_mask.png'))>0
ok=np.array(Image.open('original/exclude.png'))==0
L=np.array(Image.open('original/target_lum.png').convert('L'))/255.
counts=[]
for s in S:
 m=np.zeros(M.shape,bool);x,y=np.round(np.array(s)[:,:2]).astype(int).T;m[y,x]=True;counts.append(distance_transform_edt(~m))
a=np.sort(counts,axis=0)
commands=json.load(open('tooth_commands.json'))
for i,(d,c) in enumerate(zip(counts,commands)):
 sel=(d==a[0])&(a[1]>35)&(d<15)&M&ok
 l=np.median(L[sel]);p=int(np.clip(round(35*(1-l)/(.583*(1-.238))),20,68))
 print(i,sel.sum(),l,p)
 c['params']['inkDensity']=p
json.dump(commands,open('variable_commands.json','w'))
