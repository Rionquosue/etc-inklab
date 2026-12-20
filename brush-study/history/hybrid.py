import json,numpy as np
orig=json.load(open('original_etc.json'));ref=json.load(open('refined_etc.json'))
tail=np.array(ref[-1]);tail=tail[(tail[:,0]<777)&(tail[:,1]>1450)]
tip=np.loadtxt('nib.csv',delimiter=',');tip=tip[tip[:,4]>=.5]
for row in orig:
 for p in row:
  angle=np.deg2rad(np.interp(p[3]*.03+5-2,tip[:,0],tip[:,3]))
  p.extend([45*np.cos(angle),45*np.sin(angle)])
# Preserve the original path list, adding the missing stroke as an independent correction.
json.dump(orig+[tail.tolist()],open('hybrid_etc.json','w'))
json.dump(orig,open('posed_etc.json','w'))
# Separate single-pen chronology for ETC. Preserve order within each tracked fragment.
for k in ['hybrid','posed']:
 ss=json.load(open(k+'_etc.json'));b=json.load(open('brush.json'));b['tipAngleFrom']='tilt' if k=='posed' else 'direction'
 json.dump([dict(command='paint.stroke',params=dict(b,points=s)) for s in ss],open(k+'_commands.json','w'))
