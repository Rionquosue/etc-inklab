"""Local online extreme learning machine. One measured replay per iteration."""
import os,sys,subprocess as sp, json, fcntl, shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from threading import BoundedSemaphore
import numpy as np

SCORERS=BoundedSemaphore(2)
from motion import LAB
import blend
from detail import evaluate
from finish import upgrade_detail,protects,detail_proposal,merit
from guard import ACTIVE, BLOCKED, eligible, migrate, objective as loss
from validate import replay_diagnostics

from inherit import BRUSH,BOUNDS,extend,brush_trial,specialist,retain
from contact import LIMITS,SEEDS,upgrade,local_probes
keys=list(ACTIVE)
low=np.array([0.,.35,10.,.01,0.,.4,0.,.15,0.,25.,.02,0.,0.,0.,.62,.76])
high=np.array([.78,2.4,340.,.85,.95,1.45,1.,18.,1.,450.,1.,.46,18.,1.,1.5,1.26])
control=[.49,1.96,195,.57,.76,.86,.46,12,1,120,1,0,0,1,1,1]
pool=[.49,1.25,155,.24,.35,.86,.46,5,.8,110,.22,.14,6,.18,1,1]
low=np.r_[low,LIMITS[0],BOUNDS[0],0.,0.]
high=np.r_[high,LIMITS[1],BOUNDS[1],1.,1.]
control+=[0.]*4+BRUSH+[0.,0.]
pool+=[0.]*4+BRUSH+[0.,0.]

def save(name,obj):
    temp=Path(name+'.tmp')
    temp.write_text(json.dumps(obj,allow_nan=False)+'\n')
    temp.replace(name)
from surrogate import candidates, distance, features, fit
def propose(rows,n,level=0,epoch=0,best=None,pending=(),seed=None):
    rng=np.random.default_rng(1729+n)
    x=np.array([r['settings'] for r in rows])
    y=np.array([[r['scores'][k] for k in keys] for r in rows])
    z=(x-low)/(high-low)
    centers,w,bias=fit(z,y,92+epoch if level==2 else 92)
    np.savez('network.tmp.npz',centers=centers,readout=w,bias=bias,
             low=low,high=high,keys=keys,architecture='quadratic-rbf-detail-v4')
    os.replace('network.tmp.npz','network.npz')
    if seed is not None:return seed
    if n==1:return pool
    ref=best or rows[0]
    anchor=(np.asarray(ref['settings'])-low)/(high-low)
    actual=np.array([ref['scores'][k] for k in keys])
    choices=candidates(z,y,anchor,rng,level)
    local_probes(choices,anchor,rng)
    if n%(13,9,7)[level]==0:return (low+choices[-1]*(high-low)).tolist()
    # Correct local residual bias against the actual incumbent. During
    # edge recovery alternate predicted edge gain and worst-score gain.
    guess=features(choices,centers)@w+bias
    error=actual-(features(anchor[None,:],centers)@w+bias)[0]
    radius=np.linalg.norm(choices-anchor,axis=1)
    pred=np.clip(guess+np.exp(-radius[:,None]**2/.25)*error,0,1)
    shortfall=np.maximum(actual[:3]-pred[:,:3],0).sum(1)
    gains=pred[:,:3]-actual[:3]
    if n%3==0:
        rank=-gains[:,0]+2*shortfall
    elif n%5==1:
        rank=-gains[:,2]+2*shortfall
    elif n%3==1:
        rank=-gains.min(1)+shortfall
    else:
        rank=loss(pred)+2*shortfall
    seen=z if not pending else np.vstack((z,(np.array(pending)-low)/(high-low)))
    nearest=distance(choices,seen)
    rank[nearest<1e-5]=np.inf
    if n%5==0:rank-=.005*np.minimum(nearest,1.)
    j=rank.argmin()
    if not np.isfinite(rank[j]):return rng.uniform(low,high).tolist()
    return (low+choices[j]*(high-low)).tolist()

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
        diagnostics['detail']=evaluate(folder/'lab_middle.ppm')
        if Path('pool-reference.ppm').exists():
            diagnostics['pool_error']=blend.pool_error(folder/'lab_middle.ppm')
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
    upgrade(data)
    extend(data)
    upgrade_detail(data)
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
                origin=None
                if 'blend' in data:
                    pending=[v[0] for v in running.values()]
                    params,origin=blend.breed(data,proposal,low,high,pending)
                    if params is None:params,origin=blend.crossover(data,proposal,pending)
                    if params is None:
                        params=blend.proposal(data,proposal,low,high,pending,level,ctl.get('count',0))
                        origin=dict(metric='blend',source=data['blend']['parents'])
                elif data['rows']:
                    pending=[v[0] for v in running.values()]
                    j=proposal-data['contact_start']
                    k=proposal-data['brush_start']
                    seed=None
                    seed=detail_proposal(data,proposal,low,high,pending)
                    if seed is not None:
                        origin=dict(metric='detail')
                    elif 0<=j<len(SEEDS):
                        seed=data.setdefault('contact_anchor',data['best']['settings'][:16])+SEEDS[j]+BRUSH+[0.,0.]
                    elif 0<=k<21 and k%3!=0:
                        seed=brush_trial(data,k-k//3-1)
                    elif k>=0 and k%3==0:
                        seed,origin=specialist(data['rows'],data['best'],pending,k//3)
                    params=propose(data['rows'],proposal,level,ctl.get('count',0),data['best'],pending,seed)
                elif proposal==0:params=control
                elif proposal==1:params=pool
                else:params=np.random.default_rng(1729+proposal).uniform(low,high).tolist()
                proposal+=1
                if any(params==other for other,_,_ in running.values()):continue
                folder=free.pop()
                running[pooler.submit(measure,params,folder)]=(params,folder,origin)
                # The unchanged control establishes both floors before exploration.
                if not data['rows']:break
            if not running:return
            done,_=wait(running,return_when=FIRST_COMPLETED)
            for future in done:
                params,folder,origin=running.pop(future)
                res,diagnostics=future.result()
                record=dict(trial=data['count']+1,settings=params,scores=res,unvalidated=diagnostics,
                            loss=float(loss(np.array(list(res.values())))))
                record['detail']=diagnostics.pop('detail')
                if 'blend' in data:
                    record['pool_error']=diagnostics.pop('pool_error')
                    record['loss']=float(blend.rank(np.array(blend.vector(record)),np.array(blend.vector(data['blend']['floor'])),data['blend']['tone']))
                if origin:record['inheritance']=origin
                data['count']+=1
                rows=data['rows']
                rows.append(record)
                if 'blend' in data:
                    accept=blend.qualifies(record,data['best']) and record['loss']<data['best']['loss']
                else:
                    accept=data['best'] is None or (protects(record,data['best']) and eligible(res,data['best']['scores']) and record['loss']<data['best']['loss'])
                if accept:
                    record['accepted']=True
                    data['best']=record
                    save('best.json',record)
                    for src,dst in [('lab_middle.ppm','best.ppm'),('candidate.txt','best.txt')]:
                        shutil.copyfile(folder/src,dst+'.tmp')
                        os.replace(dst+'.tmp',dst)
                prior=data.get('challenger',data['best'])
                if 'blend' not in data and merit(record,data['best']) < merit(prior,data['best']):
                    data['challenger']=record
                    save('challenger.json',record)
                    shutil.copyfile(folder/'lab_middle.ppm','challenger.tmp')
                    os.replace('challenger.tmp','challenger.ppm')
                data['rows']=retain(rows,data['best'],data.get('challenger'))
                save('state.json',data)
                save('status.json',dict(completed=data['count'],workers=workers,best=data['best'],challenger=data.get('challenger'),last=record,blocked=BLOCKED,ready=False))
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
