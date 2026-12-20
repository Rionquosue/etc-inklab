from pathlib import Path
import json
p=Path('anglelab/src/replay.rs');s=p.read_text()
s=s.replace('let ang = (b[1] - a[1]).atan2(b[0] - a[0]);','''let ang = if let (Some(tx),Some(ty))=(s[i][4].as_f64(),s[i][5].as_f64()) {ty.atan2(tx)} else {(b[1] - a[1]).atan2(b[0] - a[0])};''')
p.write_text(s)
d=json.load(open('guided.json'))
for a,b in zip(d['strokes'],json.load(open('guided_etc.json'))):
 for u,v in zip(a,b): u.extend(v[4:])
json.dump(d,open('angle.json','w'))
