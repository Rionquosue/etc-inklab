"""Measure registered opacity error using InkLab's unoccluded film probes."""
import numpy as np
import sys
from scipy.spatial import cKDTree

def measure(file):
    probes=np.fromfile('probes.bin','<u2').reshape(-1,3)
    path=np.loadtxt('path.txt')
    with np.load('motion.npz') as m:
        idx,rows=np.unique(m['maps'],return_index=True)
        target=m['ref'].ravel()[rows]
    values=np.fromfile(file,'u1')/255
    assert len(probes)==len(values)
    t,x,y=probes[idx].T
    dist,nearest=cKDTree(path[:,1:3]).query(np.c_[x,y])
    age=t-path[nearest,4]
    # The test area is fixed by source geometry and source opacity alone.
    good=(age>=50)&(age<=650)&(target>.22)
    err=values[idx]-target
    print(file,'n',good.sum(),'opacity MAE',np.mean(abs(err[good])).round(5))
    for lo,hi in [(50,250),(250,450),(450,651)]:
        k=good&(age>=lo)&(age<hi)
        if k.any(): print(lo,hi,k.sum(),np.round([target[k].mean(),values[idx][k].mean(),np.abs(err[k]).mean()],4))
if __name__=='__main__':
    for file in sys.argv[1:]:measure(file)
