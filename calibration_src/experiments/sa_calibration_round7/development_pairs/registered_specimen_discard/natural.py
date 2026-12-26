from . import source
from ..combined_hand_and_sear.campaign import run_job
import gzip,json
def run(edition=None,picker_only=False):
    if edition is None:
        from .descendants import edition
    prior,job=source.data()
    _,payload=run_job(job,edition.__name__,2000);r=json.loads(payload)
    assert r['determinism']['matched'] and r['actions'][:len(prior['prefix'])]==prior['prefix'] and len(r['actions'])>len(prior['prefix'])
    prefix='PICKER_ONLY_' if picker_only else ''
    path=source.HERE/(prefix+'ROUTE.json.gz');path.write_bytes(gzip.compress(payload.encode() if isinstance(payload,str) else payload,mtime=0))
    summary=dict(seed=job['seed'],from_actions=len(prior['prefix']),actions=len(r['actions']),floor=r['engine_floor'],result=r['reason'],cause=r['cause'],
        partial=r['incomplete_action_sets'],first_partial=r['first_partial'],repeat=r['determinism'],archive=source.campaign.sha(path),signature=edition.interface_signature().state_sha256)
    if r['reason']!='loss' and r['reason']!='win':
        e,s,f=source.replay(edition,job,r['actions'][:-1]);b=source.parent.old.snap(e,f);f=source.step(s,f,r['actions'][-1]);a=source.parent.old.snap(e,f)
        for snap in (b,a):snap.pop('cards',None)
        source.campaign.write(source.HERE/'NEXT.json',json.loads(json.dumps(dict(last_action=r['actions'][-1],before=b,after=a),default=dict)))
    source.campaign.write(source.HERE/(prefix+'NATURAL.json'),summary);print(summary,flush=True)
if __name__=='__main__':run()
