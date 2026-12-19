"""Branch at the first physical board and replay both original campaigns to their natural endpoints twice."""
import gzip
import json
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..matching_inventory import branches,session as prior
from ..combined_hand_and_sear.campaign import run_job
from . import edition,source

def run():
    parts=[]
    for i in source.CASES:
        case=source.campaign.read(source.HERE/f'CASE_{i}.json')
        trial=bind(branches.one,edition=edition,positions=SimpleNamespace(HERE=source.HERE),session=prior)(i)
        _,raw=run_job(case['job'],edition.__name__,2000)
        data=json.loads(raw)
        n=len(case['prefix'])
        assert data['determinism']['matched'] and data['actions'][:n]==case['prefix'] and len(data['actions'])>case['original_stop']
        path=source.HERE/f'RUN_{i}.json.gz'
        path.write_bytes(gzip.compress(raw.encode() if isinstance(raw,str) else raw,mtime=0))
        parts.append(dict(index=i,floor=data['engine_floor'],count=len(data['actions']),reason=data['reason'],cause=data['cause'],
                          partial=data['incomplete_action_sets'],repeat=data['determinism'],prefix=n,next_action=data['actions'][n],
                          route=source.campaign.sha(path),pairs=len(trial['pairs'])))
        print(parts[-1],flush=True)
    source.campaign.write(source.HERE/'NATURAL.json',dict(signature=edition.interface_signature().state_sha256,routes=parts))
if __name__=='__main__':run()
