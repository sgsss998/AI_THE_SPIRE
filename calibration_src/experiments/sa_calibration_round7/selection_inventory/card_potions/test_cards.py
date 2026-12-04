from dataclasses import dataclass,replace
import json
from experiments.sa_calibration_round7.selection_inventory.card_potions import session,audit

@dataclass(frozen=True)
class State:
    vector:tuple
@dataclass(frozen=True)
class Frame:
    state:State
    page:str='DELEGATED'
    done:bool=False
    supported_actions:tuple=(False,)*193

def frame(wire,code):
    v=[0]*3323;v[7]=1;v[905]=2;v[17]=wire;v[3176]=code
    return Frame(State(tuple(v)))


def test_distinguish_discard_from_use_and_reject_impossible_target():
    for wire in audit.WIRES:
        start=frame(wire,0);used=frame(0,6*wire);discarded=frame(0,0)
        assert not audit.audit_frame(used) and not audit.audit_transition(start,70,used)
        assert audit.audit_transition(start,70,discarded)[0]['kind']=='held_card_potion_queue'
        assert audit.audit_frame(frame(0,6*wire+1))[0]['kind']=='card_potion_queue_at_3'


def test_actual_original_offers_and_controlled_upgrade_branches():
    doc=json.loads((session.HERE/'RESULT.json').read_text())
    for case in doc['cases']:
        if 'faces' in case:
            assert case['faces']==case['vanilla_original_java_faces']
            assert all(b['simulator_rng_after_pick']==case['end_original_timing']['sixty'][1] for b in case['branches'])
            assert any(b['action']==177 for b in case['branches'])==(case['potion']!='COLORLESS_POTION')
        else:
            assert all(c['after']==c['upgrade_before']+int(c['eligible']) for c in case['physical_hand'])
