from . import capture,edition
from ..combined_hand_and_sear.campaign import run_job
import gzip,json

def run():
    problem=capture.campaign.read(capture.HERE/'INPUT.json')
    _,encoded=run_job(problem['job'],edition.__name__,2000)
    record=json.loads(encoded)
    end=len(problem['prefix'])
    assert record['determinism']['matched'] and record['actions'][:end]==problem['prefix'] and len(record['actions'])>end
    route=capture.HERE/'ROUTE.json.gz'
    route.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    data=dict(signature=edition.interface_signature().state_sha256,registered=end,first_actions=record['actions'][end:end+4],
        outcome=record['reason'],actions=len(record['actions']),floor=record['engine_floor'],cause=record['cause'],
        incomplete=record['incomplete_action_sets'],replay=capture.campaign.sha(route))
    capture.campaign.write(capture.HERE/'NATURAL.json',data)
    print(data,flush=True)
if __name__=='__main__':run()
