"""Local online extreme learning machine. One measured replay per iteration."""
import os,sys,subprocess as sp, json, fcntl, shutil
from pathlib import Path
import numpy as np
from motion import LAB, scores

keys=['iou','tone','edge','diffusion','front_motion','pigment_motion']
low=np.array([0.,.35,10.,.01,0.,.4,0.,.15,0.,25.,.02,0.,0.,0.,.62,.76])
high=np.array([.78,2.4,340.,.85,.95,1.45,1.,18.,1.,450.,1.,.46,18.,1.,1.5,1.26])
control=[.49,1.96,195,.57,.76,.86,.46,12,1,120,1,0,0,1,1,1]
pool=[.49,1.25,155,.24,.35,.86,.46,5,.8,110,.22,.14,6,.18,1,1]
def save(name,obj):
    temp=Path(name+'.tmp')
    temp.write_text(json.dumps(obj,allow_nan=False)+'\n')
    temp.replace(name)
def loss(y):
    deficit=np.maximum(.90-y,0)
    return deficit.max(-1)+np.mean(deficit**2,axis=-1)
def propose(rows,n):
    rng=np.random.default_rng(1729+n)
    x=np.array([r['settings'] for r in rows])
    y=np.array([[r['scores'][k] for k in keys] for r in rows])
    z=(x-low)/(high-low)
    # Fixed nonlinear hidden layer and a fitted six-output ridge readout.
    fixed=np.random.default_rng(92)
    w=fixed.normal(0,.75,(len(low),48))
    b=fixed.uniform(-1,1,48)
    def hidden(v):
        return np.c_[v,np.tanh((v-.5)@w+b)]
    h=hidden(z)
    center=y.mean(0)
    gram=h.T@h+.04*np.eye(h.shape[1])
    coef=np.linalg.solve(gram,h.T@(y-center))
    np.savez('network.tmp.npz',weights=w,bias=b,readout=coef,center=center,low=low,high=high,keys=keys)
    os.replace('network.tmp.npz','network.npz')
    if n==1:return pool
    top=z[np.argsort(loss(y))[:8]]
    # Explore the entire domain alongside mutations of measured elites.
    choices=rng.random((1024,len(low)))
    choices[:896]=np.clip(top[rng.integers(len(top),size=896)]+rng.normal(size=(896,len(low)))*rng.choice([.015,.05,.16],(896,1)),0,1)
    if n%11==0:return (low+choices[-1]*(high-low)).tolist()
    a=hidden(choices)
    pred=np.clip(a@coef+center,0,1)
    uncertainty=np.sqrt(np.maximum(0,(a*np.linalg.solve(gram,a.T).T).sum(1)))
    objective=loss(pred)-(.02 if n%4==0 else .002)*uncertainty
    for j in np.argsort(objective):
        if np.min(np.linalg.norm(z-choices[j],axis=1))>1e-5:
            return (low+choices[j]*(high-low)).tolist()
    return pool

def measure(params):
    Path('candidate.txt').write_text(' '.join(map(str,params)))
    sp.run(['build/release/inklab','middle','candidate.txt'],check=True,
           env=dict(os.environ,INKLAB_COMPACT='1'),stderr=sp.PIPE)
    res=json.loads(sp.check_output([sys.executable,LAB/'scripts/score.py',Path.cwd(),'middle','--raw']))
    res.update(scores())
    assert set(res)==set(keys) and all(np.isfinite(v) and 0<=v<=1 for v in res.values())
    return res

def run():
    lock=open('worker.lock','w')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if Path('READY.json').exists():return
    state=Path('state.json')
    data=json.loads(state.read_text()) if state.exists() else dict(count=0,rows=[],best=None)
    while not Path('PAUSE').exists():
        rows=data['rows']
        params=propose(rows,data['count']) if rows else control
        res=measure(params)
        record=dict(trial=data['count']+1,settings=params,scores=res,loss=float(loss(np.array(list(res.values())))))
        data['count']+=1
        rows.append(record)
        if data['best'] is None or record['loss']<data['best']['loss']:
            data['best']=record
            save('best.json',record)
            shutil.copyfile('lab_middle.ppm','best.ppm')
            shutil.copyfile('candidate.txt','best.txt')
        if len(rows)>512:
            data['rows']=sorted(rows[:-384],key=lambda r:r['loss'])[:128]+rows[-384:]
        save('state.json',data)
        save('status.json',dict(completed=data['count'],best=data['best'],last=record))
        if min(res.values())>=.9:
            repeat=measure(params)
            if min(repeat.values())>=.9:
                save('READY.json',dict(candidate=record,repeat=repeat))
                try:
                    sp.run(['notify-send','InkLab','All six scores reached 90% twice. Review READY.json in '+str(Path.cwd())],timeout=10)
                except (OSError,sp.TimeoutExpired):pass
                return
if __name__=='__main__':run()
