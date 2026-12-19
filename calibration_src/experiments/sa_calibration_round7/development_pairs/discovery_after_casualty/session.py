"""Restore the verified three-card offer while one ordinary defeated enemy remains on screen."""
from dataclasses import replace
from ...death_family import session as fight
from ..retail_combat.retained_split import decision_pages

def offer_actions(raw,frame,env):
    selection=raw.choice_metadata['selection']
    if (selection['task_name']!='DISCOVERY' or not selection['combat_select_active'] or selection['input_state']!=2
            or selection['multi_task'] or selection['pick_count']!=1 or selection['selected_original_slots_in_order']
            or raw.hand_order.active or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):
        return None
    rows=raw.choice_metadata['choices']
    if len(rows) not in (3,4):return None
    expected={}
    identities=set()
    for i,row in enumerate(rows):
        k=322+6*i
        skip=i==3
        expected_kind='SKIP' if skip else 'CARD'
        operation='skip_offers' if skip else 'select_offered_card'
        source='displayed_skip' if skip else 'displayed_card_offers'
        ref=row['source_ref']
        if not (row['slot']==i and row['sim_action']==81+i and row['kind_name']==expected_kind and
                row['described'] and row['legal'] and ref['public_slot']==i and ref['base_offset']==k and ref['container']==source
                and raw.raw_base[k:k+6]==(row['kind'],*row['parameters'],1) and env.is_valid(81+i)):
            return None
        if not skip:
            card=row['card_identity']
            if (not card['native_id'] or card['observation_id']!=raw.raw_base[k+1]
                    or card['enum_id']+1!=card['observation_id'] or card['native_id'] in identities):return None
            identities.add(card['native_id'])
        expected[177 if skip else 110+i]=(81+i,operation)
    pairs={b.policy_id:(b.simulator_id,b.operation) for b in raw.bindings}
    actual={i for i,b in enumerate(raw.backend_mask) if b}
    if (len(pairs)!=len(raw.bindings) or pairs!=expected or actual!={v[0] for v in expected.values()} or
            set(expected)!={i for i,b in enumerate(frame.supported_actions) if b}):return None
    return expected

def attach(owner):
    pages=decision_pages(owner)
    prior=pages._publish;e=pages._backing
    def publish(frame):
        before=pages._source
        out=prior(frame)
        if (before is None or before.done or frame.done or out.action_gaps!=('death_boundary_unknown',)
                or any(out.supported_actions) or frame.action_gaps or frame.policy_mask!=frame.supported_actions
                or frame.state.vector[3:10]!=before.state.vector[3:10] or frame.page!='DELEGATED'):
            return out
        r=e._raw;env=e._source._env
        if (r is not e._source._current or frame.engine_steps!=r.engine_steps or env.steps!=r.engine_steps
                or frame.state.vector[993:1253]!=r.raw_base[993:1253] or not offer_actions(r,frame,env)):
            return out
        w=fight.r3.ordinary.observer().inspect(env)
        dead=fight.casualties(frame,w)
        if not dead or not dead[0] or dead[1] or w['input']!=2 or w['queue'] or any(w['rows'][i]['powers'] for i in dead[0]):
            return out
        pages.phase=fight.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
