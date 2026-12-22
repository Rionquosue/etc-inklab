"""Preserve measured specialists and replay their individual controls."""
import numpy as np

BRUSH=[0.,24.,48.,.115,42.,.029,3.8]
BOUNDS=([-.35,6.,10.,0.,8.,.005,1.],[.45,85.,180.,.32,125.,.075,7.5])
# Indices in the shared replay vector. Order reflects contact, colour and transport.
GROUPS={
    'iou':[(16,17,19),(14,15),(16,17,18,19),(14,15,16,17,18,19),
           (20,21,22),(23,24),(25,26)],
    'tone':[(0,5),(1,4,6),(10,12,13),(25,26)],
    'edge':[(3,7),(8,9),(10,11,13),(20,23,24)],
}
def extend(data):
    for r in data['rows']+[data['best']]:
        if r is None:continue
        if len(r['settings'])==20:r['settings']+=BRUSH
        if len(r['settings']) not in (27,29,49):raise ValueError('Invalid bristle settings')
    data.setdefault('brush_start',max(data['count'],data['contact_start']+14))

def brush_trial(data,j):
    # One bristle parameter at a time on a fixed base.
    anchor=data.setdefault('brush_anchor',data['best']['settings'][:])
    axis=j%7
    v=anchor.copy()
    v[20+axis]=[.22,52.,105.,.22,90.,.055,6.][axis] if j<7 else [-.16,11.,20.,.04,18.,.012,2.][axis]
    return v

def specialist(rows,best,pending,n):
    # Replay isolated changes and partial blends. Never copy donor scores.
    key=('iou','iou','tone','iou','edge')[n%5]
    parent=best['settings']
    blocked={tuple(r['settings']) for r in rows}
    blocked.update(map(tuple,pending))
    blocked.add(tuple(parent))
    for k in dict.fromkeys((key,'iou','tone','edge')):
        leaders=sorted(rows,key=lambda r:-r['scores'][k])[:12]
        for donor in leaders:
            if donor['scores'][k]<=best['scores'][k]:break
            groups=GROUPS[k]
            for cols in groups+[(i,) for i in sorted(set(sum(groups,())))]:
                for share in (1.,.5,.25):
                    v=parent.copy()
                    for i in cols:
                        v[i]=donor['settings'][i] if share==1 else parent[i]+share*(donor['settings'][i]-parent[i])
                    if tuple(v) not in blocked:
                        return v,dict(source=donor['trial'],base=best['trial'],metric=k,
                                      columns=list(cols),fraction=share)
    return None,None

def retain(rows,best,challenger=None):
    if len(rows)<=512:return rows
    recent=rows[-384:]
    seen={r['trial'] for r in recent}
    keep=[]
    def add(r):
        if len(keep)<128 and r['trial'] not in seen:
            seen.add(r['trial'])
            keep.append(r)
    add(best)
    if challenger:add(challenger)
    if len(best["settings"])==49:
        for r in parents(rows):add(r)
    for key in GROUPS:
        for r in sorted(rows,key=lambda a:-a['scores'][key])[:12]:add(r)
    for r in sorted(rows[:-384],key=lambda a:a['loss']):add(r)
    return keep+recent

def overall(row):
    return sum(row['scores'][key] for key in ('iou','tone','edge','diffusion')) / 4

def parents(rows):
    """Reserve the strongest full genomes plus leaders at different counts."""
    leaders=sorted(rows,key=overall,reverse=True)
    pool=leaders[:12]
    counts={r['settings'][29] for r in pool}
    for r in leaders[12:]:
        count=r['settings'][29]
        if count not in counts:
            pool.append(r)
            counts.add(count)
            if len(pool)==24:break
    return pool
