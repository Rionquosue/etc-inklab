import json,os
from pathlib import Path
b=json.load(open('brush.json'));b['tipAngleFrom']='tilt'
for k,opt in dict(pigment=dict(inkDensity=52),capillary=dict(spread=50,absorbency=65),combined=dict(inkDensity=52,spread=50,absorbency=65),tooth=dict(inkDensity=52,spread=50,absorbency=65,granulation=52,grainScale=65,grainStrength=90)).items():
 d=Path(k);d.mkdir(exist_ok=True)
 json.dump(dict(b,**opt),open(d/'brush.json','w'));(d/'guided_etc.json').write_bytes(Path('guided_etc.json').read_bytes())
