from dataclasses import replace
import json
from experiments.sa_calibration_round7.selection_inventory.card_potions.test_cards import frame
from experiments.sa_calibration_round7.selection_inventory.remaining_belt import session,audit

def test_accept_only_correct_kind_of_target():
    for w,n in audit.WIRE.items():
        aim=n in session.TARGETS;source=frame(w,0);v=list(source.state.vector);v[999]=1
        source=replace(source,state=replace(source.state,vector=tuple(v)))
        right=frame(0,6*w+int(aim));wrong=frame(0,6*w+int(not aim))
        assert not audit.audit_frame(right)
        assert audit.audit_frame(wrong)
        assert not audit.audit_transition(source,75 if aim else 70,right)
        assert audit.audit_transition(source,75 if aim else 70,wrong)

def test_original_swift_branch():
    doc=json.loads((session.HERE/'NATIVE_SWIFT.json').read_text());before,used,confirmed=doc['potion']
    assert doc['seed']==59 and doc['original_game_without_fixture']
    assert before['physical_selected']==used['physical_selected']
    assert used['state']['belt'][0]=='Potion Slot' and before['actual_hand']==used['actual_hand']
    assert len(doc['drawn_physical'])==3 and used['physical_selected'][0][0] in confirmed['discard_uuids']
