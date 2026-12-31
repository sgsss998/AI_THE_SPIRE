from hashlib import sha256
import json
from . import edition,probe
from ... import campaign, episode, settled_process_branches as baseline
from ...death_family import session as battle
from ...death_family.thief_rewards.observation.build import observer as purse_reader
from ...late_shops.courier.training import campaign as batch,geometry,admission
from ...wall.verify import legal

def resources(engine,frame):
    raw=engine._raw;v=frame.state.vector
    if not v[7]:
        return dict(hp=v[0],gold=v[2],belt=list(v[17:22]),page=frame.page)
    raw_rows=battle.r3.ordinary.rows(raw.raw_base)
    monsters=battle.r3.ordinary.observer().inspect(engine._source._env)['rows']
    purses=list(purse_reader().values(engine._source._env,frame.engine_steps,tuple(int(z[0]) for z in raw_rows)))
    assert list(v[3122:3127])==purses
    return dict(hp=v[0],gold=v[2],belt=list(v[17:22]),purses=purses,
                monsters=[dict(id=r['id'],hp=r['hp'],max_hp=r['max'],block=r['block'],targetable=r['targetable'],
                               public_powers={k:int(v[993+i*52+j]) for k,j in battle.STATUS.items() if v[993+i*52+j]})
                          for i,r in enumerate(monsters)],piles=probe.cards(engine))

def branches(seed):
    record=probe.source(seed);actions=record['actions']
    _,_,old=probe.replay(baseline,seed,actions)
    e,s,f=probe.replay(edition,seed,actions)
    assert not legal(old) and old.action_gaps==('death_boundary_unknown',)
    mapping={b.policy_id:b.simulator_id for b in e._raw.bindings}
    assert legal(f)==sorted(mapping) and f.policy_mask==f.supported_actions and not f.action_gaps
    initial=resources(e,f); paths=[]
    for public,physical in mapping.items():
        eng,session,frame=probe.replay(edition,seed,actions)
        kernel=eng._source._env.clone()
        assert kernel.is_valid(physical) and kernel.step(physical)
        result=probe.step(session,frame,public)
        assert tuple(kernel.observe())==eng._raw.raw_base
        typed=resources(eng,result)
        paths.append(dict(public=public,physical=physical,source=episode.fingerprint(frame).hex(),
                          engine_observation_sha256=sha256(episode.state_bytes(tuple(kernel.observe()))).hexdigest(),
                          after_public_sha256=episode.fingerprint(result).hex(),page=result.page,
                          after_rights=legal(result),after_gaps=result.action_gaps,after=typed))
    return dict(seed=seed,source_inputs=len(actions),last_original_action=actions[-1],registered_process=record['process_rng'],
                baseline_page=old.page,baseline_gap=old.action_gaps,condition=initial,
                public_to_physical=mapping,checked_all_physical_branches=len(paths),branches=paths)

def policy_repeats():
    registration=campaign.read(campaign.RUNS/'discovery-courier-200-v70/manifest.json')
    jobs=[j for j in registration['jobs'] if j['seed'] in probe.SEEDS]
    receipts=[]
    for j in jobs:
        _,data=batch.worker(j,edition.__name__,registration['cap'])
        r=json.loads(data);src=probe.source(j['seed'])['actions']
        matches=r['actions'][:len(src)]==src
        assert r['determinism']['matched'] and matches and len(r['actions'])>len(src)
        admission.check_process(r,j)
        receipts.append(dict(seed=j['seed'],strategy=j['strategy'],steps=len(r['actions']),original_prefix_matches=matches,
                             end=r['reason'],end_floor=r['engine_floor'],stop=r['cause'],partial=r['incomplete_action_sets'],
                             semantic_counts=r['semantic_counts'],repeat=r['determinism'],process_rng=r['process_rng']))
    return receipts

def run():
    rows=[]
    for seed in probe.SEEDS:
        r=branches(seed);rows.append(r);print(seed,r['checked_all_physical_branches'],flush=True)
    replay=policy_repeats();shape=geometry.describe(edition.interface_signature())
    campaign.write(probe.HERE/'RESULT.json',dict(edition=edition.__name__,state_sha256=edition.interface_signature().state_sha256,
                    model_state=shape.width,model_actions=shape.actions,branches=rows,full_campaign_replays=replay))
    print([(r['seed'],r['end'],r['end_floor']) for r in replay],flush=True)
if __name__=='__main__':run()
