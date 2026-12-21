"""Small radial-basis network with pairwise brush interactions."""
import numpy as np

def features(z, centers):
    v = z - .5
    j, k = np.triu_indices(z.shape[1])
    dist = (z*z).sum(1)[:, None] + (centers*centers).sum(1) - 2*z@centers.T
    return np.c_[v, v[:, j]*v[:, k], np.exp(-dist/.9)]

def fit(z, y, seed):
    # Centers come from measured trials. Center both sides of the ridge fit
    # so the unpenalized output bias tracks the training distribution.
    rng = np.random.default_rng(seed)
    centers = z[rng.choice(len(z), min(48,len(z)), replace=False)]
    h = features(z, centers)
    m = h.mean(0)
    a = h-m
    gram = a.T@a + .04*np.eye(a.shape[1])
    w = np.linalg.solve(gram, a.T@(y-y.mean(0)))
    return centers, w, y.mean(0)-m@w

def distance(a,b):
    sq = (a*a).sum(1)[:,None]+(b*b).sum(1)-2*a@b.T
    return np.sqrt(np.maximum(0,sq.min(1)))

def candidates(z, y, anchor, rng, level):
    # A strict incumbent gate may have only one feasible parent. Keep
    # other specialists available for crossover without promoting them.
    leaders=z[y[:,:3].argmax(axis=0)]
    other=leaders[rng.integers(3,size=1024)]
    choices=np.tile(anchor,(1024,1))
    choices[512:768] += rng.uniform(.02,.45,(256,1))*(other[512:768]-anchor)
    choices[768:]=np.where(rng.random(other[768:].shape)<.18,other[768:],anchor)
    mask=rng.random(choices.shape)<rng.choice([.06,.18,.5,1.],(1024,1))
    scale=rng.choice([.008,.025,.07,.16],(1024,1))
    choices+=mask*rng.normal(size=choices.shape)*scale
    # Always probe individual controls in both directions.
    axes=np.eye(len(anchor))
    offsets=np.vstack([axes*d for d in (.01,-.01,.05,-.05,.15,-.15)])
    choices[:len(offsets)]=anchor+offsets
    wide=(64,192,320)[level]
    choices[-wide:]=rng.random((wide,len(anchor)))
    return np.clip(choices,0,1)
