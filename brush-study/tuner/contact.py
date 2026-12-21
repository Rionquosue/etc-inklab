"""Upgrade neutral replay rows and seed measured contact perturbations."""
import numpy as np

# Tip trim, belly response, light transfer reduction, shaft deflection.
LIMITS=([-.25,-.2,0.,-.3],[.85,.22,1.,.3])
SEEDS=[
    [.35,0.,0.,0.], [0.,.06,0.,0.], [0.,0.,.75,0.],
    [0.,0.,0.,.11], [0.,0.,0.,-.11],
    [.35,.06,.55,.07], [.25,.04,.5,-.07],
    [.15,.035,0.,.03],[.5,.1,.65,0.],[0.,0.,.98,.04],
    [.15,.08,.25,.14],[.45,.025,.2,-.14],
    [.1,.02,0.,0.],[.25,.05,.45,0.],
]

def upgrade(data):
    if 'contact_start' in data:
        return
    for row in data['rows']+[data['best']]:
        if row is None:continue
        if len(row['settings'])==16:
            row['settings']+= [0.]*4
        if len(row['settings'])!=20:
            raise ValueError('Unknown contact settings')
    data['contact_start']=max(2,data['count'])
    if data['best']:
        data['contact_anchor']=data['best']['settings'][:16]

def local_probes(choices,anchor,rng):
    # Isolate tip geometry on some candidates instead of moving every
    # transport control at once. Preserve one-axis probes at the front.
    choices[192:384]=anchor
    steps=rng.choice([.01,.04,.10],(192,1))
    choices[192:384,16:20]=np.clip(anchor[16:20]+steps*rng.normal(size=(192,4)),0,1)
    if len(anchor)>=27:
        choices[384:512]=anchor
        choices[384:512,20:27]=np.clip(anchor[20:27]+steps[:128]*rng.normal(size=(128,7)),0,1)
