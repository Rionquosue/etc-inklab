"""Constrained tuning of a measured contact and wash combination."""
from functools import lru_cache
from pathlib import Path
import os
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
    # Interpolate loading between the two trials and isolate strength changes.
    probes=[(0.,.94),(0.,.88),(.135,.94),(.0675,.97),(.2025,.91),(.25,.88),(.27,.9),
            (0.,.84),(.09,.9),(.18,.95),(.22,.89),(.27,.86),(.245,.89),(.05,.85)]
    if 0<=j<len(probes):
        v=seed.copy()
        v[0],ratio=probes[j]
        v[5]*=ratio
        return v.tolist()
    rows=[r for r in data['rows'] if 'pool_error' in r]
    x=np.array([r['settings'] for r in rows])
    y=np.array([vector(r) for r in rows])
    lo=low[FREE];span=(high-low)[FREE]
    z=(x[:,FREE]-lo)/span
    centers,w,b=fit(z,y,92+epoch if level==2 else 92)
    np.savez('network.tmp.npz',centers=centers,readout=w,bias=b,low=lo,high=lo+span,
             inputs=FREE,keys=OUTPUTS,architecture='constrained-blend')
    os.replace('network.tmp.npz','network.npz')
    rng=np.random.default_rng(1729+n)
    ref=np.array(vector(data['best']))
    target=cfg['tone']
    score=rank(y,ref,target)
    top=z[np.argsort(score)[:8]]
    opts=top[rng.integers(len(top),size=1024)].copy()
    opts[:256]=(seed[FREE]-lo)/span
    opts[256:512]=(np.array(data['best']['settings'])[FREE]-lo)/span
    delta=rng.normal(size=opts.shape)*rng.choice([.005,.018,.045,.1],(1024,1))
    mask=rng.random(opts.shape)<(.17+level*.05)
    mask[:128,2:]=False
    mask[:128,:2]=True
    opts=np.clip(opts+delta*mask,0,1)
    if level:
        count=64*level
        opts[-count:]=rng.random((count,len(FREE)))
    guess=features(opts,centers)@w+b
    merit=rank(guess,ref,target)
    if pending:z=np.vstack([z,(np.array(pending)[:,FREE]-lo)/span])
    dist=distance(opts,z)
    if n%5==0:merit-=.03*np.minimum(dist,1.)
    merit[dist<1e-5]=np.inf
    chosen=opts[merit.argmin()] if np.isfinite(merit).any() else rng.random(len(FREE))
    v=seed.copy()
    v[FREE]=np.clip(lo+span*chosen,low[FREE],high[FREE])
    return v.tolist()
