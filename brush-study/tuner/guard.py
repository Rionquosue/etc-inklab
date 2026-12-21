"""Selection rules for trials with unvalidated movement observations."""
import numpy as np

ACTIVE=('iou','tone','edge','diffusion')
BLOCKED=('front_motion','pigment_motion')
VERSION='guarded-appearance-1'

def eligible(candidate,incumbent):
    return all(candidate[k]>=incumbent[k] for k in ('iou','tone','edge'))

def objective(y):
    # Inputs can include the archived extra columns. Never learn from them.
    deficit=np.maximum(.9-np.asarray(y)[...,:len(ACTIVE)],0)
    return deficit.max(-1)+np.mean(deficit**2,axis=-1)

def migrate(data):
    if data.get('version')==VERSION:return data
    rows=data['rows']
    if rows:
        control=next(row for row in rows if row['trial']==1)
        for r in rows:
            r['scores']={k:r['scores'][k] for k in ACTIVE}
            r['loss']=float(objective(list(r['scores'].values())))
        control['accepted']=True
        data['best']=control
    data['version']=VERSION
    return data
