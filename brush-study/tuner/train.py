"""Local online extreme learning machine. One measured replay per iteration."""
import os,sys,subprocess as sp, json, fcntl, shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from threading import BoundedSemaphore
import numpy as np

SCORERS=BoundedSemaphore(2)
from motion import LAB
from guard import ACTIVE, BLOCKED, eligible, migrate, objective as loss
from validate import replay_diagnostics

keys=list(ACTIVE)
low=np.array([0.,.35,10.,.01,0.,.4,0.,.15,0.,25.,.02,0.,0.,0.,.62,.76])
high=np.array([.78,2.4,340.,.85,.95,1.45,1.,18.,1.,450.,1.,.46,18.,1.,1.5,1.26])
control=[.49,1.96,195,.57,.76,.86,.46,12,1,120,1,0,0,1,1,1]
pool=[.49,1.25,155,.24,.35,.86,.46,5,.8,110,.22,.14,6,.18,1,1]
def save(name,obj):
    temp=Path(name+'.tmp')
    temp.write_text(json.dumps(obj,allow_nan=False)+'\n')
    temp.replace(name)
def propose(rows,n,level=0,epoch=0,best=None):
    rng=np.random.default_rng(1729+n)
    x=np.array([r['settings'] for r in rows])
    y=np.array([[r['scores'][k] for k in keys] for r in rows])
    z=(x-low)/(high-low)
    # Fixed nonlinear hidden layer and a fitted six-output ridge readout.
    fixed=np.random.default_rng(92+epoch if level==2 else 92)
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
    floor=np.array([best['scores'][k] for k in keys[:2]]) if best else y[0,:2]
    feasible=np.all(y[:,:2]>=floor,axis=1)
    top=z[feasible][np.argsort(loss(y[feasible]))[:8]]
    if not len(top):top=z[:1]
    # Explore the entire domain alongside mutations of measured elites.
    choices=rng.random((1024,len(low)))
    choices[:896]=np.clip(top[rng.integers(len(top),size=896)]+rng.normal(size=(896,len(low)))*rng.choice([.015,.05,.16],(896,1)),0,1)
    if level:
        # More global proposals. Mutate individual controls independently
        # around the best examples for each score, including weaker metrics.
        leaders=z[y.argmax(axis=0)]
        base=leaders[rng.integers(len(leaders),size=256)]
        choices[:256]=np.where(rng.random(base.shape)<.18,rng.random(base.shape),base)
        choices[384:]=rng.random(choices[384:].shape)
    if n%(11,5,3)[level]==0:return (low+choices[-1]*(high-low)).tolist()
    a=hidden(choices)
    pred=np.clip(a@coef+center,0,1)
    uncertainty=np.sqrt(np.maximum(0,(a*np.linalg.solve(gram,a.T).T).sum(1)))
    objective=loss(pred)-(1+level)*(.02 if n%4==0 else .002)*uncertainty
    objective+=np.maximum(floor-pred[:,:2],0).sum(axis=1)
    for j in np.argsort(objective):
        if np.min(np.linalg.norm(z-choices[j],axis=1))>1e-5:
            return (low+choices[j]*(high-low)).tolist()
    return pool

def prepare_slot(i):
    folder=Path.cwd()/f'slot-{i}'
    folder.mkdir(exist_ok=True)
    for name in ('paper.bin','grain.bin','bristle.bin','path.txt','rgb','etc-display',
                 'probes.bin','target.json','target_lum.png','target_rgb.png',
                 'target_mask.png','exclude.png','strokes2k.json'):
        item=folder/name
        if not item.exists():
            item.symlink_to(Path.cwd()/name)
    return folder

def measure(params,folder):
    (folder/'candidate.txt').write_text(' '.join(map(str,params)))
    sp.run([Path.cwd()/'build/release/inklab','middle','candidate.txt'],check=True,
           cwd=folder,env=dict(os.environ,INKLAB_COMPACT='1'),timeout=480,stderr=sp.PIPE)
    with SCORERS:
        res=json.loads(sp.check_output([sys.executable,LAB/'scripts/score.py',folder,'middle','--raw'],timeout=180))
        diagnostics=replay_diagnostics(folder)
    assert set(res)==set(keys) and all(np.isfinite(v) and 0<=v<=1 for v in res.values())
    return res,diagnostics

def run():
    lock=open('worker.lock','w')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if Path('READY.json').exists():return
    state=Path('state.json')
    data=json.loads(state.read_text()) if state.exists() else dict(count=0,rows=[],best=None)
    if data['rows'] and 'version' not in data:
        raise RuntimeError('Archive and migrate the unguarded checkpoint first')
    data=migrate(data)
    workers=min(7,max(1,int(os.environ.get('INKLAB_WORKERS','1'))))
    if not Path('xpost').exists():Path('xpost').symlink_to(LAB/'video')
    free=[prepare_slot(i) for i in range(workers)]
    running={}
    proposal=data['count']
    with ThreadPoolExecutor(max_workers=workers) as pooler:
        while True:
            while free and not Path('PAUSE').exists():
                watch=Path('watch.json')
                ctl=json.loads(watch.read_text()) if watch.exists() else {}
                level=ctl.get('level',0)
                if data['rows']:
                    params=propose(data['rows'],proposal,level,ctl.get('count',0),data['best'])
                elif proposal==0:params=control
                elif proposal==1:params=pool
                else:params=np.random.default_rng(1729+proposal).uniform(low,high).tolist()
                proposal+=1
                if any(params==other for other,_ in running.values()):continue
                folder=free.pop()
                running[pooler.submit(measure,params,folder)]=(params,folder)
                # The unchanged control establishes both floors before exploration.
                if not data['rows']:break
            if not running:return
            done,_=wait(running,return_when=FIRST_COMPLETED)
            for future in done:
                params,folder=running.pop(future)
                res,diagnostics=future.result()
                record=dict(trial=data['count']+1,settings=params,scores=res,unvalidated=diagnostics,
                            loss=float(loss(np.array(list(res.values())))))
                data['count']+=1
                rows=data['rows']
                rows.append(record)
                if data['best'] is None or (eligible(res,data['best']['scores']) and record['loss']<data['best']['loss']):
                    record['accepted']=True
                    data['best']=record
                    save('best.json',record)
                    for src,dst in [('lab_middle.ppm','best.ppm'),('candidate.txt','best.txt')]:
                        shutil.copyfile(folder/src,dst+'.tmp')
                        os.replace(dst+'.tmp',dst)
                if len(rows)>512:
                    archive=sorted(rows[:-384],key=lambda r:r['loss'])[:128]
                    if data['best'] not in rows[-384:] and data['best'] not in archive:
                        archive[-1]=data['best']
                    data['rows']=archive+rows[-384:]
                save('state.json',data)
                save('status.json',dict(completed=data['count'],workers=workers,best=data['best'],last=record,blocked=BLOCKED,ready=False))
                if not BLOCKED and min(res.values())>=.9:
                    repeat,_=measure(params,folder)
                    if min(repeat.values())>=.9:
                        save('READY.json',dict(candidate=record,repeat=repeat))
                        try:
                            sp.run(['notify-send','InkLab','All six scores reached 90% twice. Review READY.json in '+str(Path.cwd())],timeout=10)
                        except (OSError,sp.TimeoutExpired):pass
                        return
                free.append(folder)
if __name__=='__main__':run()
