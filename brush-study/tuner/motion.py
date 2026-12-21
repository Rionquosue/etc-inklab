"""Registered film observations and signed optical-density change in fixed patches."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

LAB=Path(__file__).resolve().parents[2]
def prepare():
    v=LAB/'video'
    meta=json.loads((LAB/'match/target.json').read_text())
    start=int(np.load(v/'start.npy')[0])
    path=np.loadtxt('path.txt')
    # Compare at the native resolution of the 30 Hz tracking frames.
    y,x=np.mgrid[0:726,0:540]
    X=np.rint(meta['ox']+(x+.5)*2*meta['scale']-.5).astype(int)
    Y=np.rint((y+.5)*2*meta['scale']-.5).astype(int)
    ok=np.asarray(Image.open(LAB/'match/exclude.png'))[Y,X]==0
    dist,idx=cKDTree(path[:,1:3]).query(np.c_[X.ravel(),Y.ravel()])
    near=(dist.reshape(x.shape)<90)&ok&(Y>=1)&(Y<1999)
    y,x=np.where(near)
    X,Y=X[near],Y[near]
    passage=path[idx.reshape(near.shape)[near],4]
    bg=meta['paper']
    lum=np.array([.299,.587,.114])
    dark=meta['ink']@lum
    entries=[]
    for ms in range(100,5201,100):
        t=np.searchsorted(path[:,4],ms-0.00001)
        if t==len(path) or abs(path[t,4]-ms)>7:continue
        frame=v/'all'/f'f_{start+ms*30//1000+1:03d}.png'
        rgb=np.asarray(Image.open(frame).convert('RGB'),dtype=float)[y,x]
        r,g,b=rgb.T
        green=(g-r>12)&(g-b>28)&(g<225)
        paper=(rgb.min(1)>175)&(np.ptp(rgb,axis=1)<50)
        alpha=np.where(green,np.clip((bg-rgb@lum)/(bg-dark),0,1),0)
        entries.append((ms,alpha,green|paper))
    records=[]
    for i,(t,a,va) in enumerate(entries[:-1]):
        u,b,vb=entries[i+1]
        if u-t!=100:continue
        good=va&vb&(passage<t-40)&(passage>t-650)
        # Avoid the moving pen and new contact in both frames.
        nearby=path[(path[:,4]>=t-40)&(path[:,4]<=u+40)]
        if len(nearby):
            good &= cKDTree(nearby[:,1:3]).query(np.c_[X,Y])[0]>70
        q=np.where(good)[0]
        if len(q):
            records.append(np.c_[np.full(len(q),t),X[q],Y[q],x[q]//6,y[q]//6,a[q],b[q]])
    data=np.vstack(records)
    t,x,y,bx,by,a,b=data.T
    key=(t*1000000+bx*1000+by).astype(int)
    _,group,counts=np.unique(key,return_inverse=True,return_counts=True)
    keep=counts[group]>=18
    _,group=np.unique(key[keep],return_inverse=True)
    points=np.vstack([np.c_[t,x,y],np.c_[t+100,x,y]]).astype('<u2')
    probes,mapping=np.unique(points,axis=0,return_inverse=True)
    probes.tofile('probes.bin')
    np.savez('motion.npz',group=group,ref=np.stack([a,b])[:,keep],maps=mapping.reshape(2,-1)[:,keep])
    print(len(probes),'observations',group.max()+1,'patch pairs',flush=True)

def changes(a,group):
    def delta(value):
        return np.bincount(group,weights=value[1]-value[0])/np.bincount(group)
    # Ignore one-pixel threshold flicker and tiny compression fluctuations.
    front=delta((a>.22).astype(float))
    density=delta(-np.log(np.maximum(.08,1-a)))
    return [np.where(abs(v)<eps,0,v) for v,eps in [(front,.06),(density,.06)]]

def agreement(x,y):
    # Sign-sensitive overlap, no credit for jointly static patches.
    return float(1-np.sum(np.abs(x-y))/max(np.sum(abs(x)+abs(y)),1e-12)) if np.any(x) else 0.

def scores(folder=Path(".")):
    with np.load('motion.npz') as m:
        ref=changes(m['ref'],m['group'])
        sim=changes(np.fromfile(folder/'readings.bin','u1')[m['maps']]/255,m['group'])
    return dict(zip(('front_motion','pigment_motion'),[agreement(a,b) for a,b in zip(ref,sim)]))

if __name__=='__main__':prepare()
