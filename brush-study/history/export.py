import json,numpy as np,csv
from pathlib import Path
a=np.loadtxt('estimates.csv',delimiter=','); d=np.loadtxt('nib.csv',delimiter=',');ts=[float(s.split(',')[0]) for s in open('pts') if s.strip()]
with open('../outputs/frames.csv','w') as out:
 w=csv.writer(out);w.writerow('frame source_seconds path_id nib_valid nib_x_px nib_y_px projected_shaft_deg cone_contrast apparent_width_at_25px nib_pressure_held_out ink_guided_pressure refined_pressure ETC_x ETC_y tilt_x_deg tilt_y_deg barrel_roll_deg'.split())
 refined=json.load(open('refined_etc.json'))
 for row in d:
  i=int(row[0]);r=a[a[:,0]==i];v=row[4]>=.5
  line=[i,ts[i],int(r[0,2]) if len(r) else '',int(v),*(row[1:4] if v else ['']*3),row[4],int(row[7]) if v else '']
  if len(r):
   r=r[0];s=np.array(refined[int(r[2])]);t=(ts[i]-ts[6])*1000
   x,y,p,_,tx,ty=[round(np.interp(t,s[:,3],c),5) for c in s.T]
   line.extend([r[9] if v else '',r[10],p,x,y,tx,ty,''])
  else:line+=['']*8
  w.writerow(line)
for k in ['refined','tip','guided','flat']:
 b=json.load(open('brush.json'))
 ss=json.load(open(k+'_etc.json'))
 def commands(tilt):
  for s in ss:
   yield {'command':'paint.stroke','params':{**b,'tipAngleFrom':tilt,'points':s}}
 json.dump(list(commands('direction')),open(k+'_commands.json','w'))
 if k=='guided':json.dump(list(commands('tilt')),open('angle_commands.json','w'))
 ev=[dict(kind='down' if i==0 else 'up' if i==len(s)-1 else 'drag',pos=dict(x=x,y=y),pressure=p,pen=dict(tilt=[tx,ty])) for s in ss for i,(x,y,p,t,tx,ty) in enumerate(s)]
 json.dump(ev,open(k+'_pointer.json','w'))
 assert all(0<=p[2]<=1 and abs(p[4])<=90 and abs(p[5])<=90 for s in ss for p in s)
print(len(ev))
