from pathlib import Path
import zipfile
out=Path('../outputs')
with zipfile.ZipFile(out/'ETC-ink-study.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 def add(group,names):
  for f in names:
   p=Path(f);z.write(p,group+p.name)
 add('', 'README.md notes.md cells.cpp finish.py replay.sh inputs.py guided_etc.json bristle.bin paper.py rice-paper.png rice-height.png'.split())
 add('',[out/'wet-crossings.jpg'])
 add('ETC/',list(Path('.').glob('*_commands.json'))+list(Path('.').glob('*_pointer.json'))+list(Path('.').glob('*_etc.json'))+['render.rs','verify.rs','brush.json'])
 add('analysis/','infer.py features.py centres.py nib.py anchors.txt pts nib.csv network.npz timing.py refine.py export.py paper_preview.py'.split())
 add('measurements/','timing.csv estimates.csv features.log joint.csv paper_metrics.json tone.json spatial.json small_scores.json runs/wick_profile.csv runs/drydown_profile.csv runs/wick.log runs/drydown.log'.split()+[out/'frames.csv'])
 add('lab/','inklab-angle-paper.patch tip.rs small_angle.json angle.json height500.raw small_angle/config.json small_angle/stroke_density_solo.json'.split())
 for n in ['guided','tip','flat']:
  if Path(n+'/scores.jsonl').exists():add('lab/'+n+'/',[n+'/scores.jsonl',n+'/config.json',n+'.log'])
with zipfile.ZipFile(out/'ETC-ink-study.zip') as z:print(len(z.namelist()),z.testzip())
