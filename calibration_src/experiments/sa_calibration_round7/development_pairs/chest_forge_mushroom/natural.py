"""Replay the three unchanged preassigned jobs twice in the normal, wide process-aware worker."""
import gzip
import json
from ..forge_with_ornithopter import source as hand
from ..joint_reward_stops import source as chests
from ..mushroom_statue_loot import source as mushrooms
from . import edition,campaign,worker

def run():
    files=campaign.files
    results=[]
    for i in (493,4939,804):
        if i==4939:
            job,old=hand.inputs()
            prefix=old['actions']
            independent=json.load(gzip.open(hand.HERE/'natural-4939.json.gz'))
            expected=dict(steps=184,floor=10)
        else:
            case=files.read(chests.HERE/f'CASE_{i}.json');job,prefix=case['job'],case['actions']
            independent=json.load(gzip.open(mushrooms.HERE/'route-804.json.gz')) if i==804 else None
            expected=dict(steps=264 if i==804 else 223,floor=16 if i==804 else 14)
        ix,raw=worker.worker(job,edition.__name__,2000);actual=json.loads(raw)
        assert ix==i and actual['actions'][:len(prefix)]==prefix and actual['reason']=='loss'
        assert actual['determinism']['matched'] and actual['determinism']['repeat_trace_sha256']==actual['trace_sha256']
        assert expected==dict(steps=len(actual['actions']),floor=actual['engine_floor'])
        if independent:assert independent['actions']==actual['actions']
        receipt=campaign.receipt(actual,job);assert receipt==actual['audited_process_sha256']
        path=campaign.HERE/f'natural-{i}.json.gz';path.write_bytes(gzip.compress(raw.encode(),mtime=0))
        r=dict(index=i,seed=job['seed'],strategy=job['strategy'],actions=len(actual['actions']),floor=actual['engine_floor'],reason=actual['reason'],
               repeated=True,warnings=actual['incomplete_action_sets'],first_warning=actual.get('first_partial'),receipt=receipt,
               trace=actual['trace_sha256'],archive=path.name,archive_sha256=files.sha(path))
        results.append(r);print(i,r['actions'],r['floor'],r['warnings'],flush=True)
    files.write(campaign.HERE/'NATURAL.json',dict(signature=edition.interface_signature().state_sha256,cases=results))
if __name__=='__main__':run()
