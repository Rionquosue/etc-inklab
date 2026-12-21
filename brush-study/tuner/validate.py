"""Matched-mask repeatability checks and ungraded optical movement diagnostics."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from motion import LAB, agreement, changes

def observe(rgb,meta):
    rgb=rgb.astype(float)
    r,g,b=rgb.T
    green=(g-r>12)&(g-b>28)&(g<225)
    clear=(rgb.min(1)>175)&(np.ptp(rgb,axis=1)<50)
    luma=np.array([.299,.587,.114])
    a=(meta['paper']-rgb@luma)/(meta['paper']-np.dot(meta['ink'],luma))
    return np.where(green,a.clip(0,1),0),green|clear

def replay_video(points,maps,meta,offset):
    t,x,y=points.astype(float).T
    X=((x-meta['ox'])/(2*meta['scale'])).astype(int)
    Y=(y/(2*meta['scale'])).astype(int)
    rgb=np.zeros((len(t),3),np.uint8)
    start=int(np.load(LAB/'video/start.npy')[0])
    for ms in np.unique(t):
        q=t==ms
        frame=start+int(round(ms*.03))+offset+1
        rgb[q]=np.asarray(Image.open(LAB/'video/all'/f'f_{frame:03d}.png').convert('RGB'))[Y[q],X[q]]
    alpha,valid=observe(rgb,meta)
    return alpha[maps],valid[maps].all(0)

def signals(a,g,xy):
    # Relative edge level cancels uniform changes in brightness. Only use
    # existing contours. Do not call first visibility boundary movement.
    counts=np.bincount(g)
    def total(v):return np.bincount(g,weights=v)
    peak=np.zeros((2,len(counts)))
    for i in range(2):np.maximum.at(peak[i],g,a[i])
    inside=(a>peak[:,g]*.5)
    area=np.stack([total(row) for row in inside])/counts
    edge=(peak.min(0)>.22)&(area[0]>0)&(area[0]<1)
    growth=np.where(edge,area[1]-area[0],0)
    # Only follow already inked interiors. A uniform gain must not move
    # the centroid. Coordinates are tracking pixels, not simulated mass.
    stable=(a.min(0)>.22)
    w=a*stable
    def centroid(row):
        return np.column_stack([total(row*c) for c in xy.T])/np.maximum(total(row)[:,None],1e-9)
    shift=centroid(w[1])-centroid(w[0])
    shift[total(stable)<18]=0
    return growth,shift

def compare(ref,sim,g,xy):
    edge,shift=signals(ref,g,xy)
    other,drift=signals(sim,g,xy)
    def length(v):return np.linalg.norm(v,axis=1).sum()
    return dict(edge_agreement=agreement(edge,other) if np.any(edge) else None,
                centroid_agreement=float(1-length(shift-drift)/(length(shift)+length(drift))) if length(shift)>0 else None,
                changing_contours=int(np.count_nonzero(edge)),
                median_centroid_displacement_px=float(np.median(np.linalg.norm(shift,axis=1)[np.any(shift!=0,axis=1)])) if np.any(shift) else None)

def validate():
    meta=json.loads(Path('target.json').read_text())
    points=np.fromfile('probes.bin','<u2').reshape(-1,3)
    with np.load('motion.npz') as d:
        g,maps,ref=d['group'],d['maps'],d['ref']
    xy=points[maps[0],1:].astype(float)/(2*meta['scale'])
    report={}
    for offset in [-1,0,1]:
        sim,valid=replay_video(points,maps,meta,offset)
        ok=valid&(np.bincount(g,weights=valid)[g]>=18)
        _,idx=np.unique(g[ok],return_inverse=True)
        a,b=ref[:,ok],sim[:,ok]
        metrics=compare(a,b,idx,xy[ok])
        for key,x,y in zip(['front','pigment'],changes(a,idx),changes(b,idx)):
            metrics[key+'_v1']=agreement(x,y)
            metrics[key+'_v1_events']=int(np.count_nonzero(x))
        metrics['patches']=int(idx.max()+1)
        report[str(offset)]=metrics
    Path('repeatability.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
if __name__=='__main__':validate()

def replay_diagnostics(folder):
    """Apply the same camera-space classifier to annotated replay samples."""
    meta=json.loads(Path('target.json').read_text())
    points=np.fromfile('probes.bin','<u2').reshape(-1,3)
    bg=np.memmap('rgb',dtype='u1',mode='r',shape=(2000,2000,3))
    a=np.fromfile(folder/'readings.bin','u1').astype(float)[:,None]/255
    surface=bg[points[:,2],points[:,1]]
    # InkLab uses #294703. Calibrate both images with the same reference endpoints.
    optical,valid=observe(np.rint(surface*(1-a)+a*[41,71,3]),meta)
    with np.load('motion.npz') as d:
        g,maps,ref=d['group'],d['maps'],d['ref']
    xy=points[maps[0],1:].astype(float)/(2*meta['scale'])
    ok=valid[maps].all(0)
    ok &= np.bincount(g,weights=ok)[g]>=18
    _,idx=np.unique(g[ok],return_inverse=True)
    return compare(ref[:,ok],optical[maps][:,ok],idx,xy[ok])
