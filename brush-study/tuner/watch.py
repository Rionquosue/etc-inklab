"""Ten-minute user timer. Only change search strategy, never the scoring gate."""
from pathlib import Path
import json, time, subprocess

def action(data, age, active, previous):
    count = data['count']
    if active == 'failed' or (active == 'active' and age >= 600):
        return 'restart',0
    if active != 'active':
        return 'idle',0
    rows=data['rows']
    if 'version' in data:
        rows=[r for r in rows if r.get('accepted',False)]
    prior = [r['loss'] for r in rows if r['trial'] <= count-50]
    if not prior or min(prior)-data['best']['loss'] >= .001:
        return 'normal',0
    # Keep the strongest search reset for sustained stalls, even if the timer
    # spans more than 50 new measurements.
    old = [r['loss'] for r in rows if r['trial'] <= count-100]
    level = 2 if old and min(old)-data['best']['loss'] < .001 else 1
    return ('diversify' if level==1 else 'reseed'),level

def run():
    state=Path('state.json')
    if not state.exists() or Path('PAUSE').exists() or Path('READY.json').exists():
        return
    path=Path('watch.json')
    previous=json.loads(path.read_text()) if path.exists() else {}
    data=json.loads(state.read_text())
    service=['systemctl','--user']
    unit='inklab-tune.service'
    active=subprocess.check_output(service+['show','-p','ActiveState','--value',unit],text=True).strip()
    age=time.time()-state.stat().st_mtime
    mode,level=action(data,age,active,previous)
    if mode=='restart' and time.time()-previous.get('restarted',0)<1200:
        mode='cooldown'
    report=dict(checked=time.time(),count=data['count'],mode=mode,level=level,
                best=data['best']['trial'],restarted=previous.get('restarted',0))
    if mode=='restart':
        report['restarted']=time.time()
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(report)+'\n')
    tmp.replace(path)
    print(report,flush=True)
    if mode=='restart' and not (Path('PAUSE').exists() or Path('READY.json').exists()):
        subprocess.run(service+['restart',unit],check=True)

if __name__=='__main__':run()
