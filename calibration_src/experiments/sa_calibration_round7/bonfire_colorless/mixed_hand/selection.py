"""Verify all original selects, deselects and Confirm for already-bound empty-belt multi-card windows."""
from dataclasses import replace
from experiments.hand_binding_v3.hand_binding import Layout
from ...selection_inventory.session import REPLACEMENT

def project(f,e):
    v=f.state.vector
    if (f.page!='DELEGATED' or f.done or REPLACEMENT not in f.action_gaps or v[5:8]!=(20,9,1)
        or any(v[17:22]) or e._source._env.steps!=f.engine_steps):return f
    r=e._raw
    if r is None or r is not e._source._current or r.engine_steps!=f.engine_steps or not r.hand_order.active:return f
    meta=r.choice_metadata;sel=meta['selection'];task=sel['task_name'];cap=sel['pick_count'];n=len(meta['choices'])
    if (meta['packet_sha256']!=r.packet_sha256 or task not in ('DISCARD','EXHAUST_MANY','GAMBLE') or
        not sel['multi_task'] or not sel['combat_select_active'] or sel['input_state']!=2 or
        (task=='DISCARD' and not 2<=cap<n) or (task=='EXHAUST_MANY' and cap not in (3,5)) or (task=='GAMBLE' and cap!=99)
        or not 1<=n<=10 or v[28]!=len(r.hand_order.selected)):return f
    layout=Layout.from_ranks(tuple(int(i) for i in v[2684:2684+n]))
    if (r.hand_order.remaining!=layout.remaining or r.hand_order.selected!=layout.selected or not layout.selected or
        tuple(sel['selected_original_slots_in_order'])!=layout.selected or set(layout.remaining+layout.selected)!=set(range(n))):return f
    expected={}
    if len(layout.selected)<cap:expected.update({110+j:(81+pos,'select_hand_card') for j,pos in enumerate(layout.remaining)})
    expected.update({179+j:(81+pos,'unselect_hand_card') for j,pos in enumerate(layout.selected)})
    if task in ('EXHAUST_MANY','GAMBLE') or len(layout.selected)==cap:expected[172]=(145,'confirm_hand_selection')
    for row in meta['choices']:
        i=row['slot']; offset=1253+6*i
        if (row['kind_name']!='CARD' or row['source_ref']['container']!='bc.cards.hand' or row['source_ref']['public_slot']!=i
            or row['card_identity']['observation_id']!=int(v[offset]) or v[offset+5]!=int(i in layout.selected)):return f
    bindings={b.policy_id:(b.simulator_id,b.operation) for b in r.bindings}
    if (bindings!=expected or {i for i,on in enumerate(r.backend_mask) if on}!={code for code,_ in expected.values()} or
        {i for i,on in enumerate(f.supported_actions) if on}!=set(expected)):return f
    gaps=tuple(x for x in f.action_gaps if x!=REPLACEMENT)
    return replace(f,policy_mask=f.supported_actions if not gaps else None,action_gaps=gaps)
