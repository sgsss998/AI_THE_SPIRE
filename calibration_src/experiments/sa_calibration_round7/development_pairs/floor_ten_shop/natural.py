import json
import gzip
from . import edition,source
from ..joint_discovery_replay import campaign as worker

def run():
    job,old=source.inputs();idx,raw=worker.run_job(job,edition.__name__,2000);r=json.loads(raw)
    assert idx==493 and r['actions'][:144]==old['actions'][:144]
    assert r['determinism']['matched'] and r['determinism']['repeat_trace_sha256']==r['trace_sha256']
    path=source.HERE/'route-493.json.gz';path.write_bytes(gzip.compress(raw.encode(),mtime=0))
    def summary(game):
        return dict(inputs=len(game['actions']),floor=game['engine_floor'],reason=game['reason'],warnings=game['incomplete_action_sets'],cause=game['cause'])
    diff=next((i for i,(a,b) in enumerate(zip(old['actions'],r['actions'])) if a!=b),None)
    result=dict(signature=edition.interface_signature().state_sha256,seed=r['seed'],strategy=r['strategy'],old=summary(old),
        candidate=summary(r),first_new_input=diff,first_partial=r['first_partial'],trace=r['trace_sha256'],archive=path.name,sha256=source.campaign.sha(path))
    source.campaign.write(source.HERE/'NATURAL.json',result)
    print(result,flush=True)
if __name__=='__main__':run()
