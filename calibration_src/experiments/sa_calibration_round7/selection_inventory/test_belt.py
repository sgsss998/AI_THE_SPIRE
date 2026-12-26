from dataclasses import replace
import json
from pathlib import Path
import pytest
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from experiments.sa_calibration_round7.wall.verify import legal,step
from experiments.sa_calibration_round7.selection_inventory import audit,belt,verify_belt
from experiments.sa_calibration_round7.selection_inventory import belt_candidate as rt


def physical_prefix():
    src=Path(__file__).resolve().parents[3]/'native_runtime/compact_fixture_hand_potion193_seed15/hand_audit/commands.jsonl'
    return [json.loads(l)['aid'] for l in src.read_text().splitlines()[:60]]


def test_stale_and_empty_slot_do_not_consume_physical_bottle():
    e,s,f=verify_belt.load(15,physical_prefix());assert legal(f)==[70,105,110,172,179]
    with pytest.raises((ValueError,UnverifiedSemanticsError)):step(s,f,106)
    assert e._raw.raw_base[17]!=0
    # Use a fresh session after a lower version rejects an unrelated unknown button.
    e,s,f=verify_belt.load(15,physical_prefix());next_frame=step(s,f,70)
    with pytest.raises((StaleFrameError,ValueError)):step(s,f,105)
    assert not next_frame.state.vector[17] and next_frame.state.vector[994]==18


def test_semantic_audit_finds_wrong_effect_and_physical_target():
    e,s,f=verify_belt.load(15,physical_prefix());drunk=step(s,f,70)
    assert not audit.audit_frame(drunk) and not audit.audit_transition(f,70,drunk)
    fields=list(drunk.state.vector);idx=next(i for i in range(3173,3223) if fields[i]);fields[idx]+=1
    corrupt=replace(drunk,state=replace(drunk.state,vector=tuple(fields)))
    assert audit.audit_frame(corrupt)[0]['kind'].startswith('pending_potion_effect')
    fields[idx]=0;missing=replace(drunk,state=replace(drunk.state,vector=tuple(fields)))
    assert audit.audit_transition(f,70,missing)[0]['kind']=='hand_drink_missing_from_waiting_queue'
    assert audit.audit_transition(f,105,drunk)[0]['kind']=='hand_discard_queued_an_effect'


def test_physical_autoplay_and_state_width_are_checked():
    f=rt.make_session().reset(15);assert not audit.audit_frame(f) and len(f.state.vector)==3323
    fields=list(f.state.vector);fields[3223:3233]=[999999,1,0,0,0,0,9,2,0,0]
    broken=replace(f,state=replace(f.state,vector=tuple(fields)))
    assert audit.audit_frame(broken)[0]['kind']=='hand_queue_outside_combat'
    fields[7]=1;broken=replace(f,state=replace(f.state,vector=tuple(fields)))
    assert audit.audit_frame(broken)[0]['kind']=='autoplay_card_at_0'
    assert audit.audit_frame(replace(f,state=replace(f.state,vector=f.state.vector[:-1])))[0]['kind']=='hand_queue_dimensions'
