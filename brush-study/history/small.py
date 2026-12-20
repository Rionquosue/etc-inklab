import json
from pathlib import Path
for k in ['original','guided','tip','flat','angle','hybrid']:
 if k=='original':a=json.load(open('original/strokes2k.json'))
 elif k=='hybrid':
  a=json.load(open('original/strokes2k.json'));a['strokes'].append([[x,y,p*105.679,t] for x,y,p,t,*_ in json.load(open('hybrid_etc.json'))[-1]])
 else:a=json.load(open(k+'.json'))
 a['size']=500;a['width_max']/=4
 for s in a['strokes']:
  for p in s:p[:3]=[v/4 for v in p[:3]]
 json.dump(a,open('small_'+k+'.json','w'))
