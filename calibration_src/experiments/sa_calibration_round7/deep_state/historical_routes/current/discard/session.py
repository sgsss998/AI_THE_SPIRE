"""Keep the original mandatory hand discard with a resting Darkling or dagger slots."""
from dataclasses import replace
from .....death_family import session as fight
from .....selection_inventory import belt
from ....regrow.session import waiting
from ....reptomancer.session import inspect as snake
from .....shop_range.audit import POT

def menu(e,f,raw):
    v=f.state.vector;sel=raw.choice_metadata['selection'];order=raw.hand_order
    if (f.page!='DELEGATED' or not order.active or not sel['combat_select_active'] or not sel['multi_task']
        or sel['input_state']!=2 or sel['task_name']!='DISCARD' or sel['pick_count'] not in (1,2,3)
        or len(order.all)!=len(set(order.all)) or not 1<=len(order.all)<=10 or raw.packet_sha256!=raw.choice_metadata['packet_sha256']):return False
    physical={b.policy_id for b in raw.bindings}
    shown={a for a,on in enumerate(f.supported_actions) if on}
    if not shown>=physical:return False
    if shown-physical:
        rights=belt.menu(f,raw)
        holders=[(i,POT.get(x)) for i,x in enumerate(v[17:22]) if x]
        if rights is None or len(holders)!=1 or holders[0][1]!='LIQUID_BRONZE':return False
        slot=holders[0][0]
        if shown-physical!={70+slot,105+slot}:return False
    elif any(v[17:22]):return False
    view=replace(f,supported_actions=tuple(i in physical for i in range(len(f.supported_actions))))
    return fight.checked_bindings(view,raw,e._source._env,set(),True)

def attach(owner):
    node=owner
    while not isinstance(node,fight.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node)),None)
        if node is None:raise RuntimeError('No physical combat session')
    pages=node.pages;old=pages._publish
    if pages._source is not None:raise RuntimeError('Install before first decision')
    def publish(f):
        prev=pages._source;r=old(f);v=f.state.vector
        if (f.done or prev is None or f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions
            or v[4:8]!=(3,20,9,1) or v[8] not in (4,5) or prev.state.vector[3:10]!=v[3:10]
            or r.action_gaps!=('death_boundary_unknown',) or any(r.supported_actions)):return r
        e=pages._backing;raw=e._raw
        if (raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]
            or not menu(e,f,raw)):return r
        w=fight.r3.ordinary.observer().inspect(e._source._env)
        if (w['queue'] not in (2,3) or w['input']!=2 or not w['in_battle'] or not w['undecided'] or w['over']
            or any(w[k] for k in ('turn_ended','end_queued','card_queue','has_horn','has_specimen'))):return r
        if v[8]==4:
            if not snake(e,f,allow_seven=True):return r
        elif not waiting(f,w):return r
        pages.phase=fight.r3.phase.CLEAR
        pages._current=replace(r,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
