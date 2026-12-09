"""Replay complete deterministic routes through the public trainer until a natural end or its first refusal."""
from concurrent.futures import ProcessPoolExecutor
import gzip,json,sys
from . import edition,source
from .gym_env import SilentA20

def run(i):
    sig=edition.interface_signature().state_sha256;folder=source.HERE/'replays'/sig
    nat=source.files.read(folder/f'NATURAL_{i}.json');row=json.loads(gzip.decompress((folder/f'ROUTE_{i}.json.gz').read_bytes()))
    j=nat['job'];rng=j['process_rng'];env=SilentA20(process_master='registered-card-selection-inventory')
    obs,info=env.reset(seed=j['seed'],options={'process_words':rng['initial_words'],'shop_pitch':rng['shop_pitch']})
    fail=None;end=None;idx=0;first=source.files.read(source.HERE/f'CASE_{i}.json')['step']
    for idx,aid in enumerate(row['actions'],1):
        if not env.action_masks()[aid]:raise AssertionError((i,idx,aid))
        try:obs,reward,terminated,truncated,info=env.step(aid)
        except ValueError as exc:
            fail=dict(step=idx,action=aid,error=str(exc),raw_page=env.engine._current.page);break
        assert not truncated and tuple(obs)==env.frame.state.vector and list(info['action_mask'])==list(env.action_masks())
        if idx==first:
            assert not env.frame.action_gaps and [int(x) for x in env.action_masks().nonzero()[0]]==nat['first']
        if terminated:
            assert idx==len(row['actions']) and info['ending']==row['reason']
            end=info['ending'];break
    assert idx>=first
    if fail:
        at=[x['step'] for x in (row['first_partial'],row['first_semantic'],row['stop']) if x and 'step' in x]
        assert at and min(at)==idx,(i,idx,at)
    elif not end:assert row['stop'] and idx==len(row['actions'])
    source.files.write(folder/f'GYM_{i}.json',dict(index=i,signature=sig,route=nat['route'],actions=len(row['actions']),
                      verified_through=idx-int(fail is not None),ending=end,external_boundary=fail,first_step=first))
    env.close();print(i,end or fail,flush=True)
if __name__=='__main__':
    cases=source.listed();ids=list(map(int,sys.argv[1:])) or list(cases)
    with ProcessPoolExecutor(max_workers=2) as p:list(p.map(run,ids))
