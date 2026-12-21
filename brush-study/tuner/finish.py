"""Separate, measured detail candidates. Historical profile scores stay comparable."""
import numpy as np
from surrogate import fit, features, distance
from detail import evaluate

def upgrade_detail(data):
    for row in data['rows']+[data['best']]:
        if row is not None and len(row['settings'])==27:
            row['settings'] += [0.,0.]
    if data.get('brush_anchor') and len(data['brush_anchor'])==27:
        data['brush_anchor'] += [0.,0.]
    data.setdefault('detail_start',max(data['count'],data['brush_start']+21))
    best=data['best']
    if best and 'detail' not in best:
        best['detail']=evaluate('best.ppm')
        for row in data['rows']:
            if row['trial']==best['trial']:row['detail']=best['detail']

def protects(a,b):
    return all(a['detail'][k]>=b['detail'][k] for k in ('sharpness','grain'))

def vector(r):
    return [r['scores'][k] for k in ('iou','tone','diffusion')]+[r['detail'][k] for k in ('sharpness','grain')]

def cost(v,ref):
    # The candidate file is for review only. Penalize losses in tone and shape.
    deficit=np.maximum(.9-v,0)
    return deficit.max(axis=-1)+np.mean(deficit**2,axis=-1)+np.maximum(ref[:2]-v[...,:2],0).sum(axis=-1)

def merit(row,best):
    return float(cost(np.array(vector(row)),np.array(vector(best))))

def detail_proposal(data,n,low,high,pending):
    best=data['best']
    j=n-data['detail_start']
    if j<0 or j%3==2:return None
    rng=np.random.default_rng(n+507)
    base=data.setdefault('detail_anchor',best['settings'].copy())
    # Vary pigment concentration and the root-to-tip gradient separately.
    seeds=[(1.,0.,0.,1.),(1.,.55,0.,1.),(1.,.25,.27,.88),
           (.995,.32,.44,.8),(1.,.32,.58,.74),(1.,.15,.4,.84),
           (1.,.4,.64,.72),(.99,.2,.18,.9),(1.,.23,.32,.8),
           (1.,.1,.58,.78),(1.,.45,.12,.94),(1.,.38,.5,.88)]
    idx=j-j//3
    if idx<len(seeds):
        pin,coat,gradient,ratio=seeds[idx]
        v=base.copy()
        v[-2:]=[pin,coat]
        v[0]=gradient
        v[5]=max(low[5],base[5]*ratio)
        return v
    rows=[r for r in data['rows'] if 'detail' in r]
    if len(rows)<4:return None
    x=(np.array([r['settings'] for r in rows])-low)/(high-low)
    y=np.array([vector(r) for r in rows])
    ref=np.array(vector(best))
    centers,w,bias=fit(x,y,92)
    top=x[np.argsort(cost(y,ref))[:6]]
    opts=top[rng.integers(len(top),size=512)].copy()
    eps=rng.normal(size=opts.shape)*rng.choice([.012,.045,.12],(512,1))
    opts+=eps*(rng.random(opts.shape)<.25)
    opts[:256,-2]=1.
    opts[256:,-2]=1.-rng.random(256)**3*.075
    opts[:128,-1]=rng.random(128)*.7
    opts=opts.clip(0,1)
    seen=x if not pending else np.vstack((x,(np.array(pending)-low)/(high-low)))
    score=cost((features(opts,centers)@w+bias).clip(0,1),ref)
    score[distance(opts,seen)<1e-5]=np.inf
    if not np.isfinite(score).any():return None
    return (low+opts[score.argmin()]*(high-low)).tolist()
