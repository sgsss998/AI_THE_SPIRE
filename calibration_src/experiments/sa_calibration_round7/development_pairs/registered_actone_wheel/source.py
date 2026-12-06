from pathlib import Path
import json,gzip
from ..registered_paid_removals import source as paid, edition as prior
from ..registered_wheel_removal import source as old, edition as old_wheel
from ..following_combat.capture import replay,step,legal
from ... import campaign
HERE=Path(__file__).resolve().parent
def job_trace(i):
    if i==3064:
        report=campaign.read(paid.HERE/'NATURAL_3064.json');file=paid.HERE/'ROUTE_3064.json.gz'
        assert report['signature']==prior.interface_signature().state_sha256 and report['archive']==campaign.sha(file)
        return paid.case(i)['job'],json.load(gzip.open(file,'rt'))['actions'],campaign.sha(file)
    grid=paid.survey.HERE/'CASE_2166.json';c=paid.case(2166);return c['job'],c['actions'],campaign.sha(grid)

def run(i):
    job,actions,hs=job_trace(i);e,s,f=replay(prior,job,actions[:-6]);rows=[]
    for n in range(7):
        row=old.current(e,f);row['after']=len(actions)-6+n;rows.append(row)
        if n<6:row['action']=actions[-6+n];f=step(s,f,row['action'])
    start=next(r for r in rows if r['event']==[1,0,3,55] or tuple(r['event'])==(1,0,3,55))
    assert rows[-1]['page']=='GRID_UNVERIFIED'
    campaign.write(HERE/f'SOURCE_{i}.json',dict(index=i,job=job,source=hs,registered=len(actions),start=start,rows=rows))
    print(i,start['after'],start['held'],start['master'][-3:],flush=True)
if __name__=='__main__':
    for i in (3064,2166):run(i)
