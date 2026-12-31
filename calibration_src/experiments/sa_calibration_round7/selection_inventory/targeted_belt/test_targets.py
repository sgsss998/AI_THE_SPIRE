import json
from dataclasses import replace
from experiments.sa_calibration_round7.selection_inventory.card_potions.test_cards import frame
from experiments.sa_calibration_round7.selection_inventory.targeted_belt import session,audit

def test_original_two_potions_wait_for_same_physical_hand_card():
    a,b,c,d=json.loads((session.HERE/'NATIVE.json').read_text())['potion']
    assert a['physical_selected']==b['physical_selected']==c['physical_selected']
    assert a['powers']==b['powers']==c['powers']
    assert dict(d['powers'][0])=={'Vulnerable':3,'Weakened':3}

def test_invalid_and_valid_queued_target():
    wire=next(iter(audit.WIRES));source=frame(wire,0);v=list(source.state.vector);v[1051]=1
    source=replace(source,state=replace(source.state,vector=tuple(v)))
    good=frame(0,6*wire+2);wrong=frame(0,6*wire+1)
    assert not audit.audit_frame(good) and not audit.audit_transition(source,80,good)
    assert audit.audit_transition(source,80,wrong)[0]['kind']=='held_potion_physical_target'
    assert audit.audit_frame(frame(0,wire*6))[0]['kind']=='targeted_hand_potion_at_3'
