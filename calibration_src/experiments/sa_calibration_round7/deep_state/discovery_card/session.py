"""A played Discovery card offers three mandatory class-card choices even with a dead combatant."""
from dataclasses import replace
from ...death_family import session as family
from silent_env.interface import InterfaceMismatch
DISCOVERY=family.schema()['enums']['CardId']['DISCOVERY']+1

def valid(e,last,frame,action,raw):
    v=frame.state.vector;a=last.state.vector
    if (last.page!='DELEGATED' or last.done or last.engine_steps+1!=frame.engine_steps
        or last.state.vector[3:8]!=v[3:8] or not isinstance(action,int) or not 0<=action<10
        or not last.supported_actions[action] or a[1253+6*action]!=DISCOVERY or v[17:22]!=a[17:22]):return False
    m=raw.choice_metadata;sel=m['selection'];choices=m['choices']
    if (sel['task_name']!='DISCOVERY' or sel['input_state']!=2 or not sel['combat_select_active'] or sel['multi_task']
        or sel['pick_count']!=1 or len(choices)!=3 or raw.hand_order.active or any(v[340:706])
        or len(raw.hand_order.remaining)>=10 or len({v[323+6*j] for j in range(3)})!=3):return False
    if [i for i,b in enumerate(frame.supported_actions) if b]!=[110,111,112] or [i for i,b in enumerate(raw.backend_mask) if b]!=[81,82,83]:return False
    if [(b.policy_id,b.simulator_id,b.choice_row,b.operation) for b in raw.bindings]!=[(110+j,81+j,j,'select_offered_card') for j in range(3)]:return False
    for i,c in enumerate(choices):
        z=322+6*i;face=int(v[z+1]);ref=c['source_ref'];card=c['card_identity']
        if (c['slot']!=i or ref['public_slot']!=i or ref['base_offset']!=z or c['sim_action']!=81+i or not c['described']
            or not c['legal'] or c['kind_name']!='CARD' or ref['container']!='displayed_card_offers'
            or (v[z],v[z+5])!=(1,1) or tuple(c['parameters'])!=v[z+1:z+5] or not 0<face<=len(e._source._backend.CARD_IDS)
            or card['observation_id']!=face or card['native_id']!=e._source._backend.CARD_IDS[face-1] or not e._source._env.is_valid(81+i)):return False
    return True

def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing combat selection owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_discovery_card',False):raise InterfaceMismatch('Install before reset')
    prior=pages._publish
    def publish(f):
        last=pages._source;action=getattr(pages,'_last_action',None);result=prior(f);v=f.state.vector
        if (last is None or f.page!='DELEGATED' or f.done or v[5:8]!=(20,9,1) or v[26]!=3
            or f.action_gaps or f.policy_mask!=f.supported_actions or pages._source is not f):return result
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253] or not valid(e,last,f,action,raw):return result
        w=family.r3.ordinary.observer().inspect(e._source._env)
        if w['input']!=2 or w['queue']!=1 or not family.casualties(f,w):return result
        out=list(result.state.vector)
        for j,m in enumerate(w['rows']):
            i=993+52*j
            if m['hp']==0 and not m['targetable'] and last.state.vector[i:i+3]==v[i:i+3]:out[i+10:i+52]=[0]*42
        gap=('combat_offer_inventory_actions_unverified',) if any(v[17:22]) else ()
        pages.phase=family.r3.phase.CLEAR
        result=replace(result,state=replace(result.state,vector=tuple(out)),supported_actions=f.supported_actions,
                       policy_mask=None if gap else f.supported_actions,action_gaps=gap)
        pages._current=result
        return result
    pages._publish=publish;pages._discovery_card=True
    return owner
