"""Use the registered policy from its ordinary opening, verifying the old prefix and terminal."""
import gzip,json,sys
from . import source,edition
from ..combined_hand_and_sear.campaign import run_job

def run(i):
    job,row,prefix=source.case(i)
    _,text=run_job(job,edition.__name__,2000)
    game=json.loads(text);assert game['determinism']['matched']
    n=len(prefix);assert game['actions'][:n]==prefix and len(game['actions'])>n
    path=source.HERE/f'ROUTE_{i}.json.gz'
    path.write_bytes(gzip.compress(text.encode(),mtime=0))
    receipt=dict(parent_first_difference=row['first_partial'],index=i,seed=job['seed'],registered_steps=n,
        first_new_actions=game['actions'][n:n+5],outcome=game['reason'],rung=game['engine_floor'],inputs=len(game['actions']),
        remaining=game['cause'],incomplete=game['incomplete_action_sets'],route_sha256=source.campaign.sha(path),
        signature=edition.interface_signature().state_sha256)
    source.campaign.write(source.HERE/f'NATURAL_{i}.json',receipt)
    print(i,receipt['outcome'],receipt['rung'],receipt['inputs'],receipt['remaining'],receipt['incomplete'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else source.CASES:run(i)
