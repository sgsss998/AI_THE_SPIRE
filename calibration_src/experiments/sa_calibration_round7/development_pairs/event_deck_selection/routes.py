"""Continue the original registered strategies and process-generator starts through the next natural terminal."""
import json
from .survey import CASES,HERE,IDS,campaign
from . import edition
from ..v77 import campaign as engine
from ..rescore import score

def run(i):
    row=campaign.read(CASES/f'{i}.json')
    job=row['job'];path=HERE/'routes'/f'{i}.json';signature=edition.interface_signature().state_sha256
    if path.exists():
        saved=campaign.read(path)
        if saved['signature']==signature and saved['job']==job:return
    _,t=engine.worker(job,edition.__name__,2000)
    r=json.loads(t);result=score(r)
    prefix=row['actions'];n=next((n for n,(x,y) in enumerate(zip(prefix,r['actions'])) if x!=y),min(len(prefix),len(r['actions'])))
    data=dict(i=i,job=job,signature=signature,original_steps=len(prefix),identical_prefix=n,
              result=result,actions=r['actions'],determinism=r['determinism'])
    campaign.write(path,data)
    print(i,n,len(prefix),result['reason'],result['floor'],result['cause'],result['flagged'],flush=True)
if __name__=='__main__':
    import sys
    (HERE/'routes').mkdir(exist_ok=True)
    for i in (map(int,sys.argv[1:]) if len(sys.argv)>1 else IDS):run(i)
