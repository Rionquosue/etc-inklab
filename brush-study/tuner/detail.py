"""Local edge transition and interior pigment texture on the registered canvas."""
from functools import lru_cache
from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy import ndimage as nd

def metrics(l,mask,ok):
    # Follow local inward normals through the half-contrast contour.
    d=1-l.astype('f')
    smooth=nd.gaussian_filter(d,1.)
    core=(smooth>.30)&nd.binary_dilation(mask,iterations=2)
    outer=core&~nd.binary_erosion(core)&ok
    y,x=np.nonzero(outer)
    gy,gx=np.gradient(smooth)
    norm=np.hypot(gy[y,x],gx[y,x]).clip(.0001)
    grid=np.arange(-8,8.1,.25)
    coords=[q[:,None]+(g[y,x]/norm)[:,None]*grid for q,g in [(y,gy),(x,gx)]]
    profiles=nd.map_coordinates(d,coords,order=1)
    bg=np.median(profiles[:,:10],axis=1)
    ink=np.median(profiles[:,-10:],axis=1)
    valid=nd.map_coordinates(ok,coords,order=0).all(1)&(ink-bg>.30)&(bg<.15)
    z=(profiles[valid]-bg[valid,None])/(ink-bg)[valid,None]
    def crossing(level):
        hits=(z[:,:-1]<level)&(z[:,1:]>=level)
        i=np.argmin(np.where(hits,abs(grid[:-1]),np.inf),axis=1)
        k=np.arange(len(i))
        return grid[i]+.25*(level-z[k,i])/np.maximum(z[k,i+1]-z[k,i],1e-6)
    span=crossing(.9)-crossing(.1)
    span=span[(span>0)&(span<=16)]
    # Local deviations in the solid interior exclude the outer contour.
    interior=nd.binary_erosion(core&ok,iterations=7)
    residual=(d-nd.gaussian_filter(d,2.))[interior]
    if not len(span) or not len(residual):return None
    return dict(width=np.percentile(span,[25,50,75]).tolist(),texture=np.percentile(abs(residual),[50,75,95]).tolist(),count=len(span))

def read(path,ok,paper,simulated):
    with Image.open(path) as img:
        if simulated:
            img=img.resize((1452,1452),Image.BOX).resize((2000,2000),Image.BILINEAR)
        rgb=np.array(img.convert('RGB'),'f')
    r,g,b=rgb.transpose(2,0,1)
    mask=(g-r>12)&(g-b>28)&(g<225)
    return metrics(np.clip(rgb@[.299,.587,.114]/paper,0,1),mask,ok)

@lru_cache(maxsize=1)
def reference(root):
    paper=json.loads((root/'target.json').read_text())['paper']
    ok=np.asarray(Image.open(root/'exclude.png'))==0
    return read(root/'target_rgb.png',ok,paper,False),ok,paper

def fidelity(ref,test):
    ref=np.asarray(ref)
    test=np.asarray(test)
    return float(np.mean(np.minimum(ref,test)/np.maximum(np.maximum(ref,test),1e-9)))

def evaluate(path):
    target,ok,paper=reference(Path.cwd())
    candidate=read(path,ok,paper,True)
    if not candidate:return dict(sharpness=0.,grain=0.,width=None)
    return dict(sharpness=fidelity(target['width'],candidate['width']),
                grain=fidelity(target['texture'],candidate['texture']),
                width=candidate['width'][1])
