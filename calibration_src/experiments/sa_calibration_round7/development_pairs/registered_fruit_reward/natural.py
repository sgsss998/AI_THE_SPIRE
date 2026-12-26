import gzip,json
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job


def run():
    p=source.HERE;io=source.io;c=io.read(p/'CASE.json');_,data=run_job(c['job'],edition.__name__,2000);r=json.loads(data)
    assert r['determinism']['matched'] and r['actions'][:357]==c['prefix']
    dest=p/'ROUTE.json.gz';dest.write_bytes(gzip.compress(data.encode(),mtime=0));old=c['prefix']+c['old_continuation']
    first=next((i+1 for i,(a,b) in enumerate(zip(old,r['actions'])) if a!=b),None)
    summary=dict(signature=edition.interface_signature().state_sha256,registered=io.sha(p/'CASE.json'),archive=io.sha(dest),
        actions=len(r['actions']),floor=r['engine_floor'],cause=r['reason'],gaps=r['incomplete_action_sets'],first_partial=r['first_partial'],
        first_strategy_choice_change=first,old_actions=len(old),repeat=r['determinism'])
    io.write(p/'NATURAL.json',summary);print(summary,flush=True)
if __name__=='__main__':run()
