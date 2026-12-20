import numpy as np,json
a=np.loadtxt('estimates.csv',delimiter=',');a=a[a[:,7]>0]
S=[json.load(open(k+'.json'))['strokes'] for k in ['original/strokes2k','guided']]
rows=[]
for r in a:
 tip=r[3:5]*2000/1452+[256.198347,0]
 q=[r[0],r[1]]
 for j,strokes in enumerate(S):
  for lag in range(5):
   t=(r[0]+1-6+lag)*1000/30 if not j else (r[1]-.241667)*1000+lag*1000/30
   d=[]
   for s in strokes:
    p=np.array(s)
    if p[0,3]-1<=t<=p[-1,3]+1:
     x=[np.interp(t,p[:,3],c) for c in p.T[:2]]
     d.append(np.linalg.norm(x-tip)*1452/2000)
   q.append(min(d) if d else np.nan)
 rows.append(q)
a=np.array(rows);np.savetxt('timing.csv',a,delimiter=',',fmt='%.4f',header='frame,pts_s,claude0,claude1,claude2,claude3,claude4,guided0,guided1,guided2,guided3,guided4')
for k in [0,1,2,3,4]:
 b=a[:,[2+k,7]];b=b[np.isfinite(b).all(1)]
 print('lag',k,len(b),np.percentile(b,[50,90],axis=0).round(1))
