"""Replay both 3445/224 parent decisions and verify the appended value before the divergent card."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from ....automaton.verify import at,step
from ....first import read,write
from ..collision import digest
from . import compose,edition,geometry

P=Path(__file__).resolve().parent
def actor(v):
    return [list(v[j:j+4]) for j in (993,1045,1097)]

def run():
    base=edition.panache_parent
    saved=read(P.parent/'COLLISION.json')
    route=read(P/'PUBLIC_PREFIX.json')
    cut=len(route['actions']);action=saved['shared_non_damaging_public_action'];seed=route['seed']
    old=base.interface_signature();sig=edition.interface_signature()
    assert old.observation_dimension==3445 and sig.observation_dimension==3446 and old.actions==sig.actions==224
    with geometry.for_runtime(edition):
        shape=geometry.describe(sig)
        assert geometry.smoke_offset(shape)==3429 and shape.extra_at==3323
    for k,v in old.metadata().items():
        if k.startswith('action'):assert sig.metadata()[k]==v
    try:compose.wrap(base,replace(old,observation_dimension=3444))
    except ValueError:pass
    else:raise AssertionError('Incorrect parent accepted')
    with gzip.open(P.parent/'VANILLA.json.gz') as inp:native=json.load(inp)['rows']
    real=[]
    for r in native:
        c=r['snapshot']['game_state']['combat_state']
        real.append(dict(countdown=next((power['amount'] for power in c['player']['powers'] if power['id']=='Panache'),0),actors=[(m['current_hp'],m['block']) for m in c['monsters']]))
    assert [r['countdown'] for r in real]==[0,5,4,3,2,1,5]
    assert real[4]['actors']==real[5]['actors']
    assert all((aa[0],aa[1])==(bb[0]-1,bb[1]-9) for aa,bb in zip(real[6]['actors'],real[5]['actors'],strict=True))
    results=[];parent_frames=[];wide_frames=[]
    with TemporaryDirectory() as tmp:
        ctl=build(tmp,P.parent/'controlled_pair.cpp','_r7_panache_controlled_pair')
        for n in (1,2):
            e,s,f=at(edition,seed,route['actions'][:cut-1])
            backend=e._source
            capture=backend._capture
            def chosen():
                ctl.set_count(backend._env,backend._env.steps,n)
                return capture()
            backend._capture=chosen
            try:f=step(s,f,route['actions'][cut-1])
            finally:del backend._capture
            parent=s.parent_frame
            assert len(parent.state.vector)==3445 and len(parent.supported_actions)==224
            assert parent==compose.trimmed(f) and f.state.vector[3445]==n and f.state.vector[974]==10
            assert not base.checks.audit_frame(parent) and not edition.checks.audit_frame(f)
            parent_frames.append(parent);wide_frames.append(f)
            # Every field in the original model, including the process and pending Cauldron values, is preserved.
            assert f.supported_actions[action] and f.policy_mask==s.real_action_mask(frame_id=f.frame_id)==parent.policy_mask
            g=step(s,f,action);v=g.state.vector;legacy=s.parent_frame
            assert g.state.vector[:-1]==legacy.state.vector and g.policy_mask==legacy.policy_mask
            assert not edition.checks.audit_transition(f,action,g) and not edition.checks.audit_frame(g)
            assert v[3445]==(5 if n==1 else 1)
            results.append(dict(count_before=n,count_after=v[3445],full_parent_S=digest(parent.state.vector),full_A=digest(parent.policy_mask),
              full_new_S=digest(f.state.vector),public_action=action,targets_before=actor(parent.state.vector),targets_after=actor(v),
              process_slice=f.state.vector[3430:3439],retained_shop=f.state.vector[3439:3445],next_legacy_S=digest(legacy.state.vector)))
    a,b=parent_frames
    assert a.state.vector==b.state.vector and a.supported_actions==b.supported_actions and a.policy_mask==b.policy_mask
    assert [i for i,(a,b) in enumerate(zip(wide_frames[0].state.vector,wide_frames[1].state.vector,strict=True)) if a!=b]==[3445]
    assert results[1]['targets_after']==results[1]['targets_before']
    assert results[0]['targets_after']==saved['controlled_pair'][0]['entities_after']
    f=wide_frames[0]
    for invalid in (0,6,-1):
        corrupted=replace(f,state=replace(f.state,vector=f.state.vector[:-1]+(invalid,)))
        assert any(x['kind']=='panache_countdown' for x in edition.checks.audit_frame(corrupted))
    output=dict(parent=base.__name__,parent_signature=old.metadata(),new_signature=sig.metadata(),seed=seed,natural_prefix=cut,
             action=action,card=saved['card'],changed_coordinates=[3445],actions_exact=True,legacy_input_renumberings=route['changes'],original=real,
             original_sha256=sha256((P.parent/'VANILLA.json.gz').read_bytes()).hexdigest(),controlled_pair=results,
             parent_checks=True,positive_and_negative=True,invalid_countdowns_rejected=3)
    write(P/'MODEL.json',output)
    print('Parent S/A identical, new S differs only at 3445; same Caltrops triggered in one branch.',flush=True)
if __name__=='__main__':run()
