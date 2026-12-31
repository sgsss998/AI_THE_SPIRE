from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_louse_choke import paired as legacy
from ..registered_corpse_hand_selection.paired import inputs
from ..following_combat.capture import replay,step
from ..registered_death_queue_families import survey
from . import candidate,ownership,routes
import sys
POSITIVES=(2484,2601,3311)
CONTROLS=(3736,6226,7723,8846,9103,9937)
def run(i):
    db=survey.d
    if i in POSITIVES:
        job,failed,path=routes.source(i,routes.wrong);prefix=failed['actions'];a=failed['stop']['action']
    else:
        c,p=inputs(i);job=c['job'];prefix,a=p[:-1],p[-1]
    e,s,f=replay(candidate,job,prefix);raw=e._raw;v=raw.raw_base;src=e._source;obs=legacy.session.battle.r3.ordinary.observer()
    before=obs.inspect(src._env);binding=next(b for b in raw.bindings if b.policy_id==a);clone=src._env.clone()
    assert clone.is_valid(binding.simulator_id) and clone.step(binding.simulator_id)
    baseline=obs.inspect(clone);owners=ownership.choke_owner(src,raw,a)
    original=None;states=[]
    if i in POSITIVES:
        original=legacy.source.HERE/f'RETAIL_{i}.json';native=db.read(original)
        check=bind(legacy.check,edition=candidate)
        states.append(check(e,f,native['rows'][0],native['inputs']['actors']))
    after=step(s,f,a);at=obs.inspect(src._env)
    excluded=ownership.barrier.gone(before,baseline,after.engine_steps)
    mark=getattr(src,'_r7_last_choke_ownership',None)
    if i in POSITIVES:
        assert owners is not None and mark==getattr(src,'_last_registered_choke')==(after.engine_steps,owners)
        assert [z[0] for z in excluded]==[owners] and baseline['rows'][owners]['block']>0
        assert not at['rows'][owners]['block'] and 'CHOKED' not in at['rows'][owners]['powers']
        states.append(check(e,after,native['rows'][1],native['inputs']['actors']))
        if len(native['rows'])==3:
            f2=step(s,after,legacy.original.FOLLOW[i]);states.append(check(e,f2,native['rows'][2],native['inputs']['actors']))
    else:assert owners is None and excluded and all(not at['rows'][q[0]]['block'] for q in excluded)
    db.write(routes.HERE/f'EFFECT_{i}.json',dict(index=i,action=a,signature=candidate.interface_signature().state_sha256,legacy_owns=owners,
                 potential_writes=excluded,raw_after=baseline['rows'],actual_after=at['rows'],previous=before['rows'],receipt=mark,
                 original_hash=db.sha(original) if original else None,original_comparisons=states))
    print(i,owners,excluded,len(states),flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:])))
