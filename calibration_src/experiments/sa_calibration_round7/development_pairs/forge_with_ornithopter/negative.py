"""Mutate isolated copies and check that a missing, stale or malformed effect remains visible."""
from dataclasses import replace
from tempfile import TemporaryDirectory
from silent_env.runtime import StaleFrameError
from . import core_entry, edition, session, source
from ...death_family.thief_rewards.observation.build import build
from ..following_combat.capture import legal, step

def queue_change(frame,from_code,to_code):
    v = list(frame.state.vector)
    i = v.index(from_code,session.START,session.START+50)
    v[i] = to_code
    return replace(frame,state=replace(frame.state,vector=tuple(v)))

def run():
    e, s, f = source.at(edition,82)
    old_e, _, old = source.at(source.parent,82)
    assert old.action_gaps == (session.belt.GAP,) and not old.supported_actions[70] and old.supported_actions[105]
    assert old.state.vector == f.state.vector
    assert set(legal(old)) | {70} == set(legal(f)) and not f.action_gaps
    k = session.reader()
    env = e._source._env
    flags = dict(valid=k.allowed(env, f.engine_steps,0,False),wrong_step=k.allowed(env,f.engine_steps+1,0,False),
                 wrong_slot=k.allowed(env,f.engine_steps,1,False),already_empty=k.allowed(env,f.engine_steps,0,True))
    controls = source.SOURCE/'controls.cpp'
    with TemporaryDirectory() as tmp:
        mutator = build(tmp,controls,'_r7_discovery_queue_negatives')
    for name,n in [('return_5_health',5),('gain_5_block',-5)]:
        trial=env.clone()
        mutator.replace(trial,n)
        flags[name]=k.allowed(trial,f.engine_steps,0,False)
        try:k.settle(trial,f.engine_steps,0,False)
        except ValueError:pass
        else:raise AssertionError(name)
    assert {name for name,flag in flags.items() if flag} == {'valid'}
    try:s.step(70,frame_id='outdated-frame',action_version=f.action_version)
    except StaleFrameError:pass
    else:raise AssertionError('A stale command consumed the potion')
    assert k.allowed(env,f.engine_steps,0,False)
    result = step(s,f,70)
    assert not result.supported_actions[70] and not result.supported_actions[105]
    orphan = queue_change(result,session.UPGRADE,0)
    no_heal = queue_change(result,session.HEAL,0)
    reversed_codes = list(result.state.vector)
    start = reversed_codes.index(session.UPGRADE,session.START,session.START+50)
    reversed_codes[start:start+2] = [session.HEAL,session.UPGRADE]
    reordered = replace(result,state=replace(result.state,vector=tuple(reversed_codes)))
    mutated = dict(orphan=edition.checks.audit_frame(orphan),missing=edition.checks.audit_transition(f,70,no_heal),
                   reversed=edition.checks.audit_frame(reordered))
    assert all(any(issue['kind']==core_entry.problem()['kind'] for issue in issues) for issues in mutated.values()), mutated
    assert not edition.checks.audit_frame(result) and not edition.checks.audit_transition(f,70,result)
    assert tuple(old_e._source._env.observe()) != tuple(env.observe())
    report = dict(parent=source.parent.interface_signature().state_sha256,signature=edition.interface_signature().state_sha256,
        source_masks=dict(parent=legal(old),candidate=legal(f)),physical_source=flags,stale_rejected=True,
        second_drink_or_discard_publicly_masked=True,corrupt_queue=mutated)
    source.campaign.write(source.HERE/'NEGATIVE.json',report)
    print(report,flush=True)
if __name__=='__main__':run()
