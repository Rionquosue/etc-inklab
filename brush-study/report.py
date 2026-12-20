"""Collect official InkLab results from the named sweeps and render a comparison."""
import sys,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
d=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
runs=[]
for suite in ('variants','refine','edge','paper-tests','finalists'):
 for line in Path(__file__).with_name(suite+'.txt').read_text().splitlines():
  name,*params=line.split()
  folder=d/name
  assert (folder/'settings').read_text().split()==params
  data=json.loads((folder/'score.json').read_text())
  data.update(name=name,parameters=list(map(float,params)))
  im=Image.open(folder/'render.png').convert('L')
  def tail(im):return np.array(im.crop((520,1470,750,1650)).convert('L'))<175
  a,b=tail(im),tail(Image.open(folder/'target_rgb.png'))
  data['tail_iou']=round((a&b).sum()/(a|b).sum(),4)
  runs.append(data)
runs.sort(key=lambda r:-r['score'])
(out/'scores.json').write_text(json.dumps(runs,indent=2)+'\n')
best=runs[0];k=best['name']
print(k,[(f,best[f]) for f in ('score','iou','tone','edge','diffusion','tail_iou','specks_lab','delay_med_lab')])
(out/'best.txt').write_text(k+' '+(d/k/'settings').read_text())
(out/'best.png').write_bytes((d/k/'render.png').read_bytes())
(out/'profile.csv').write_bytes((d/k/'middle_profile.csv').read_bytes())
board=Image.new('RGB',(1800,1170),'#f9f8f4');dr=ImageDraw.Draw(board)
def label(x,y,t,n):
 dr.text((x,y),t,font=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-Bold.ttf',n),fill='#182e2b')
label(40,24,'Ink + shaft angle   /   Pigment and paper tuning',43)
for i,(path,title) in enumerate([(d/'balanced/render.png','Balanced   73.64%'),(out/'best.png',k.capitalize()+'   %.2f%%'%(best['score']*100)),(d/k/'target_rgb.png','Procreate reference')]):
 x=40+585*i; im=Image.open(path);label(x,111,title,30)
 board.paste(im.crop((435,360,1635,1690)).resize((546,605)),(x,174))
 board.paste(im.crop((560,783,1106,1063)),(x,808))
label(40,1104,'Native-resolution detail below each image. Scores average shape, tone, edge profile and ink appearance timing.',23)
board.save(out/'comparison.jpg',quality=96)
