"""Constrained tuning of a measured contact and wash combination."""
from functools import lru_cache
from pathlib import Path
import os,json
BRISTLES=json.loads(Path(__file__).with_name("bristles.json").read_text())

import numpy as np
from PIL import Image
from scipy import ndimage
from surrogate import fit, features, distance

# Keep paper gain, pores, fibre, pooling, filtration and coating fixed.
FREE=[0,5,3,7,8,9,10,11,13,14,15,16,17,18,19,20,21,22,23,24,25,26]
OUTPUTS=['tone','iou','sharpness','grain','width','pool_error']

def darkness(file):
    with Image.open(file) as im:
        rgb=np.asarray(im.resize((500,500),Image.BOX),dtype='f')
    return 1.-np.clip((rgb@np.array([.299,.587,.114],dtype='f'))/227.381,0,1)

@lru_cache(maxsize=1)
def reference():
    d=darkness('pool-reference.ppm')
    with Image.open('exclude.png') as im:
        ok=np.asarray(im.resize((500,500),Image.BOX))==0
    mask=ndimage.binary_erosion((d>.25)&ok,iterations=2)
    if mask.sum()<100:raise ValueError('Missing pool reference')
    return ndimage.gaussian_filter(d,2.)[mask],mask

def pool_error(file):
    # Fixed interior of the source wash. Low pass excludes individual fibres.
    ref,mask=reference()
    return float(np.mean(abs(ndimage.gaussian_filter(darkness(file),2.)[mask]-ref)))

def vector(row):
    s,d=row['scores'],row['detail']
    return [s['tone'],s['iou'],d['sharpness'],d['grain'],d['width'] or 16.,row['pool_error']]

def qualifies(row,base):
    y,b=vector(row),vector(base)
    return all(y[k]>=b[k] for k in range(4)) and y[4]<=b[4] and y[5]<=b[5]

def rank(y,ref,target):
    return (np.maximum(target-y[...,0],0)+y[...,5]+
            np.maximum(ref[:4]-y[...,:4],0).sum(-1)+
            np.maximum(y[...,4]-ref[4],0)/ref[4]+np.maximum(y[...,5]-ref[5],0))

def proposal(data,n,low,high,pending,level,epoch):
    cfg=data['blend']
    seed=np.asarray(cfg['seed'])
    j=n-cfg['start']
    strands=len(seed)>29
    free=FREE
    if strands:
        free=FREE+list(range(29,29+len(BRISTLES)))
        low=np.r_[low,[x[2] for x in BRISTLES]]
        high=np.r_[high,[x[3] for x in BRISTLES]]
        counts=[32,96,128,192,256,384,512]
        if 0<=j<len(counts):
            v=seed.tolist()
            v[29]=counts[j]
            return v
    # Interpolate loading between the two trials and isolate strength changes.
    probes=[(0.,.94),(0.,.88),(.135,.94),(.0675,.97),(.2025,.91),(.25,.88),(.27,.9),
            (0.,.84),(.09,.9),(.18,.95),(.22,.89),(.27,.86),(.245,.89),(.05,.85)]
    if not strands and 0<=j<len(probes):
        v=seed.copy()
        v[0],ratio=probes[j]
        v[5]*=ratio
        return v.tolist()
    rows=[r for r in data['rows'] if 'pool_error' in r]
    x=np.array([r['settings'] for r in rows])
    y=np.array([vector(r) for r in rows])
    lo=low[free];span=(high-low)[free]
    z=(x[:,free]-lo)/span
    centers,w,b=fit(z,y,92+epoch if level==2 else 92)
    np.savez('network.tmp.npz',centers=centers,readout=w,bias=b,low=lo,high=lo+span,
             inputs=free,keys=OUTPUTS,architecture='constrained-blend')
    os.replace('network.tmp.npz','network.npz')
    rng=np.random.default_rng(1729+n)
    ref=np.array(vector(data['best']))
    target=cfg['tone']
    score=rank(y,ref,target)
    top=z[np.argsort(score)[:8]]
    opts=top[rng.integers(len(top),size=1024)].copy()
    opts[:256]=(seed[free]-lo)/span
    opts[256:512]=(np.array(data['best']['settings'])[free]-lo)/span
    delta=rng.normal(size=opts.shape)*rng.choice([.005,.018,.045,.1],(1024,1))
    mask=rng.random(opts.shape)<(.17+level*.05)
    mask[:128,2:]=False
    mask[:128,:2]=True
    opts=np.clip(opts+delta*mask,0,1)
    if level:
        count=64*level
        opts[-count:]=rng.random((count,len(free)))
    if strands:
        col=free.index(29)
        opts[:,col]=np.rint(opts[:,col]*511)/511
        # Include isolated mutations alongside interactions.
        for k in range(29,len(seed)):
            c=free.index(k)
            i=128+2*(k-29)
            opts[i:i+2]=(np.array(data['best']['settings'])[free]-lo)/span
            opts[i:i+2,c]=np.clip(opts[i:i+2,c]+np.array([-.05,.05]),0,1)
        opts[:,col]=np.rint(opts[:,col]*511)/511
    guess=features(opts,centers)@w+b
    merit=rank(guess,ref,target)
    if pending:z=np.vstack([z,(np.array(pending)[:,free]-lo)/span])
    dist=distance(opts,z)
    if n%5==0:merit-=.03*np.minimum(dist,1.)
    merit[dist<1e-5]=np.inf
    chosen=opts[merit.argmin()] if np.isfinite(merit).any() else rng.random(len(free))
    v=seed.copy()
    v[free]=np.clip(lo+span*chosen,low[free],high[free])
    result=v.tolist()
    if strands:result[29]=round(result[29])
    return result

# Candidate donors can miss a guard. Only measured offspring may replace best.
TRAITS = {
    'tone': [(0,5,10), (38,39,40), (41,42,43,44), (25,26)],
    'sharpness': [(29,30,31,35), (36,37), (45,46,47,48), (16,17,18,19)],
    'edge': [(3,7,11,13), (20,21,22), (29,36,37), (45,46,47,48)],
    'diffusion': [(3,7), (8,9), (11,13), (32,33,34)],
    'iou': [(14,15), (16,17,18,19), (20,21,22), (29,31,35)],
    'grain': [(36,37), (30,32,33,34), (45,46,47,48)],
    'pool': [(10,11,13), (23,24,25,26), (38,39,40), (41,42,43,44)],
}

def crossover(data, n, pending):
    base = data['best']
    if len(base['settings']) != 49 or n % 2:
        return None, None
    def overall(row):
        return sum(row['scores'][k] for k in ('tone','edge','iou','diffusion'))
    def value(row, key):
        if key == 'pool':
            return -row['pool_error']
        return row['scores'][key] if key in row['scores'] else row['detail'][key]
    floor = overall(base)
    donors = [r for r in data['rows'] if overall(r) > floor]
    seen = {tuple(r['settings']) for r in data['rows']}
    seen.update(map(tuple, pending))
    rng = np.random.default_rng(n)
    keys = list(TRAITS)
    offset = (n // 2) % len(keys)
    for key in keys[offset:] + keys[:offset]:
        winners = [r for r in donors if value(r,key) > value(base,key)]
        winners.sort(key=lambda r: (value(r,key), overall(r)), reverse=True)
        # Diversify parents across counts, including the best overall scorer.
        parents = {}
        if winners:
            leader = max(winners, key=overall)
            parents[leader['trial']] = leader
        counts = set()
        for r in winners:
            count = r['settings'][29]
            if count not in counts:
                parents[r['trial']] = r
                counts.add(count)
            if len(counts) >= 12:
                break
        for donor in rng.permutation(list(parents.values())):
            groups = TRAITS[key]
            for idx in rng.permutation(len(groups)):
                cols = groups[idx]
                for share in (1., .5, .25, .75):
                    v = base['settings'].copy()
                    for i in cols:
                        v[i] += share * (donor['settings'][i] - v[i])
                    v[29] = round(v[29])
                    if tuple(v) not in seen:
                        return v, dict(metric=key, source=donor['trial'],
                                       base=base['trial'], columns=cols, fraction=share)
    return None, None

def breed(data,n,low,high,pending):
    """Refine a full near-win, changing only a few controls per replay."""
    from inherit import parents
    if n%7 not in (0,1) or len(data['best']['settings'])!=49:
        return None,None
    pool=parents(data['rows'])
    champion=data['best']
    rng=np.random.default_rng(4821+n)
    parent=pool[0] if n%7==0 else pool[1+(n//7)%max(1,len(pool)-1)] if len(pool)>1 else pool[0]
    original=parent['settings']
    seen={tuple(r['settings']) for r in data['rows']}
    seen.update(map(tuple,pending))
    span=np.r_[high-low,[hi-lo for _,_,lo,hi in BRISTLES]]
    lo=np.r_[low,[v[2] for v in BRISTLES]]
    weak=[key for key in ('iou','tone','edge','diffusion')
          if parent['scores'][key]<champion['scores'][key]]
    weak += [key for key in ('sharpness','grain')
             if parent['detail'][key]<champion['detail'][key]]
    if parent['pool_error']>champion['pool_error']:weak.append('pool')
    for attempt in range(24):
        v=original.copy()
        if weak and attempt<8 and n%7==0:
            key=rng.choice(weak)
            cols=TRAITS[key][rng.integers(len(TRAITS[key]))]
            share=rng.choice([.125,.25,.5])
            for i in cols:v[i]+=share*(champion['settings'][i]-v[i])
        else:
            cols=rng.choice(FREE+list(range(29,len(v))),size=rng.integers(1,4),replace=False)
            for i in cols:
                v[i]=float(np.clip(v[i]+rng.normal()*span[i]*rng.choice([.005,.02,.05]),lo[i],lo[i]+span[i]))
        v[29]=round(v[29])
        if tuple(v) not in seen:
            return v,dict(metric='near_win',source=parent['trial'],base=champion['trial'],
                          columns=[i for i,x in enumerate(v) if x!=original[i]])
    return None,None
