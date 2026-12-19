"""Replay the proposed merged version against the calibrated full-path reference."""
from hashlib import sha256
from pathlib import Path
from struct import Struct
import json
from ..natural_act_four import arena
from ..natural_act_four.corpse_observation import candidate as corpses,verify as proof
from ..registered_exploder_timer import edition as old
from ...deep_state.natural import run as route
from . import edition

HERE = Path(__file__).resolve().parent
def run():
    plan = json.loads((arena.HERE/'ACT4_FURTHEST.json').read_bytes())
    control = corpses.wrap(old)
    sessions = [m.make_session() for m in (control, edition)]
    a,b = [s.reset(plan['seed'],ascension=20,final_act=True) for s in sessions]
    digest = sha256()
    pack = Struct('<3657f')
    original = proof.original('uninterrupted')
    for step,action in enumerate([*plan['actions'],None]):
        assert a.state.vector == b.state.vector and a.supported_actions == b.supported_actions, step
        assert (a.done,a.page,a.action_gaps) == (b.done,b.page,b.action_gaps), step
        assert not edition.checks.audit_frame(b), step
        digest.update(pack.pack(*b.state.vector))
        digest.update(bytes(b.supported_actions))
        if step in proof.STEPS:
            for slot in proof.STEPS[step]:
                row = original[step]['combat_state']['monsters'][slot]
                start = corpses.BASES[slot]
                assert row['is_gone'] and not row['powers'] and not any(b.state.vector[start+10:start+52]),(step,slot)
        if action is not None:
            assert b.supported_actions[action],step
            a = route.step(sessions[0],a,action)
            after = route.step(sessions[1],b,action)
            assert not edition.checks.audit_transition(b,action,after),step
            b = after
    assert b.done and b.state.vector[:5] == (31,66,74,56,4) and len(plan['actions']) == 837
    result = dict(seed=plan['seed'],signature=edition.interface_signature().state_sha256,
        reference=control.interface_signature().state_sha256,decisions=837,decision_boundaries=838,
        fields_per_observation=3657,action_slots=224,changed_boundaries=0,original_gone_slots=7,
        final_hp=31,max_hp=66,gold=74,heart_floor=56,full_state_and_action_stream=digest.hexdigest())
    (HERE/'HEART.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)

if __name__=='__main__':run()
