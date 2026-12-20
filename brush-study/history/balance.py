import json,numpy as np
from pathlib import Path
def mass(n):return np.loadtxt('small_'+n+'/brush.csv',delimiter=',',skiprows=1)[:,6:8].sum(0)
for key in ['load','motion','both']:
 n='small_balanced_'+key;d=Path(n);d.mkdir(exist_ok=True)
 w,c=mass('control')/mass(key)
 cfg=json.load(open('small_control/config.json'));cfg.update(name=n,load=.6*w,density_scale=.5*c/w)
 json.dump(cfg,open(d/'config.json','w'))
 for f in ['strokes2k.json','stroke_density_solo.json']:(d/f).write_bytes((Path('small_control')/f).read_bytes())
