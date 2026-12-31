import json
from dataclasses import replace
from experiments.sa_calibration_round7.selection_inventory.card_potions.test_cards import frame
from experiments.sa_calibration_round7.selection_inventory.residual_potions import session,audit

def test_fruit_requires_immediate_increase_in_both_hp_representations():
    before=frame(audit.FRUIT,0);wrong=frame(0,0);v=list(wrong.state.vector)
    for i in (0,1,898,899):v[i]=5
    right=replace(wrong,state=replace(wrong.state,vector=tuple(v)))
    assert audit.audit_transition(before,70,wrong)
    assert not audit.audit_transition(before,70,right)
    assert not audit.audit_frame(frame(0,audit.MEMORY*6))

def test_selected_instance_returns_to_hand_after_confirmation():
    cases=json.loads((session.HERE/'RESULT.json').read_text())['cases']
    memories=[c for c in cases if c['potion']=='LIQUID_MEMORIES']
    assert len(memories)==6
    for c in memories:
        assert len({r['instance'] for r in c['choices']})==len(c['discard_before'])
        assert [row['instance'] for row in c['choices']]==[x[1] for x in c['discard_before']]
