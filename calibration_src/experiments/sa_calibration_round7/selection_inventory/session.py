"""Bind a complete empty-belt hand menu to its current physical card rows."""
from dataclasses import replace
from experiments.hand_binding_v3.hand_binding import Candidate, STATE_VERSION, layout_from_candidate
from ..hand_edges.session import controls

SETUP_GAPS=frozenset(('setup_optional_controls_outside_observed_scope','setup_potion_controls_unverified'))
REPLACEMENT='additional_hand_replacement_unverified'


def last_retain(frame,engine):
    raw=engine._raw
    if (frame.page!='DELEGATED' or raw is not engine._source._current or raw.engine_steps!=frame.engine_steps
            or raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or not raw.hand_order.active):
        return False
    v=frame.state.vector
    layout=layout_from_candidate(Candidate(STATE_VERSION,v[:3118]))
    data=raw.choice_metadata['selection'];rows=raw.choice_metadata['choices']
    if (data['task_name']!='RETAIN' or not data['combat_select_active'] or not data['multi_task']
        or not data['can_pick_zero'] or data['input_state']!=2 or tuple(data['selected_original_slots_in_order'])!=(0,)
        or layout.selected!=(0,) or layout.remaining or layout.selected!=raw.hand_order.selected
        or raw.hand_order.remaining or len(rows)!=1 or v[28]!=1 or v[2684]!=-1):
        return False
    row,=rows
    if (row['kind_name']!='CARD' or row['slot']!=0 or row['sim_action']!=81 or not row['legal']
        or row['source_ref']['container']!='bc.cards.hand' or row['source_ref']['public_slot']!=0
        or row['card_identity']['observation_id']!=int(v[1253]) or v[1258]!=1):
        return False
    return ({(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings}
            =={(172,145,'confirm_hand_selection'),(179,81,'unselect_hand_card')}
            and {i for i,ok in enumerate(raw.backend_mask) if ok}=={81,145}
            and {i for i,ok in enumerate(frame.supported_actions) if ok}=={172,179})


def project(frame,engine):
    if (frame.done or frame.policy_mask is not None or len(frame.action_gaps)!=1
        or frame.state.vector[5:8]!=(20,9,1) or frame.state.vector[16:22]!=(2,0,0,0,0,0)
        or engine._source._env.steps!=frame.engine_steps or engine._raw.state.vector[16:22]!=frame.state.vector[16:22]):
        return frame
    gap,=frame.action_gaps
    if gap in SETUP_GAPS:
        complete=bool(controls(engine,frame,engine._raw))
    elif gap==REPLACEMENT:
        complete=last_retain(frame,engine)
    else:return frame
    return replace(frame,policy_mask=frame.supported_actions,action_gaps=()) if complete else frame
