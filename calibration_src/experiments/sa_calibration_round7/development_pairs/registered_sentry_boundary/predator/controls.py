"""Check every model-visible state and action on two other registered Sentry routes."""
import gzip
import json
from .. import source
from ...registered_unified_candidate import edition as baseline, campaign as first
from ...following_combat.capture import replay,step
from . import edition,campaign

def run():
    sig=baseline.interface_signature().state_sha256
    root=first.HERE/'cohort'/sig
    results=[]
    for index in (2571,5103):
        path,=root.glob(f'*/routes/{index:04d}.json.gz')
        record=json.loads(gzip.decompress(path.read_bytes()))
        identity=record['identity']
        job=identity['job']
        old=record['row']
        assert identity['signature']==sig and index==job['index'] and first.receipt(old,job)==old['audited_process_sha256']
        _,s,a=replay(baseline,job,[])
        _,t,b=replay(edition,job,[])
        for j,action in enumerate([*old['actions'],None]):
            assert (a.state.vector,a.supported_actions,a.policy_mask,a.action_gaps,a.done,a.page)==(
                    b.state.vector,b.supported_actions,b.policy_mask,b.action_gaps,b.done,b.page),(index,j)
            if action is not None:
                a=step(s,a,action);b=step(t,b,action)
        results.append(dict(index=index,source=source.campaign.sha(path),seed=job['seed'],
                            matched_states=j+1, reason=old['reason'], cause=old['cause'],floor=old['engine_floor']))
    source.campaign.write(campaign.HERE/'CONTROLS.json',dict(baseline=sig, edition=edition.interface_signature().state_sha256,rows=results))
    print(results,flush=True)

if __name__=='__main__':
    run()
