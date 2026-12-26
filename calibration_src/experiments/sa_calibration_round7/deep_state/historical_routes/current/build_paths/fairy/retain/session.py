"""Retain zero or one physical hand card beside the living Awakened One and fallen Cultists."""
from dataclasses import replace
from experiments.sa_calibration_round7.selection_inventory import belt
from ....awakened import session as cultists
from .. import session as fairy


def physical(frame,raw,kernel):
    sel=raw.choice_metadata['selection']
    order=raw.hand_order
    if (raw.packet_sha256!=raw.choice_metadata['packet_sha256'] or not order.active or not sel['combat_select_active']
            or not sel['multi_task'] or sel['input_state']!=2 or sel['task_name']!='RETAIN'
            or sel['pick_count']!=1 or not sel['can_pick_zero'] or sel['can_pick_any_number']
            or not 1<=len(order.all)<=10 or len(set(order.all))!=len(order.all) or len(order.selected)>1):
        return False
    bound={b.policy_id for b in raw.bindings}
    shown={a for a,on in enumerate(frame.supported_actions) if on}
    drops=set()
    if any(frame.state.vector[17:22]):
        rights=belt.menu(frame,raw)
        if rights is None or not fairy.belt(frame):
            return False
        drops,uses,known=rights
        if not known or uses or len(drops)!=1:
            return False
    if shown!=bound|drops or bound&drops or 172 not in bound:
        return False
    cards=replace(frame,supported_actions=tuple(i in bound for i in range(len(frame.supported_actions))))
    return cultists.fight.checked_bindings(cards,raw,kernel,set(),True)


def attach(owner):
    fight=cultists.fight
    node=owner
    while not isinstance(node,fight.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','owner','base','_owner') if k in vars(node)),None)
        if node is None:
            raise RuntimeError('No combat settlement')
    pages=node.pages
    previous=pages._publish
    if pages._source is not None or getattr(pages,'_awakened_retain',False):
        raise RuntimeError('Install once before combat')
    def publish(frame):
        before=pages._source
        result=previous(frame)
        v=frame.state.vector
        if (before is None or frame.done or frame.page!='DELEGATED' or v[4:9]!=(3,20,9,1,7)
                or before.state.vector[3:10]!=v[3:10] or frame.action_gaps or frame.policy_mask!=frame.supported_actions
                or result.action_gaps!=('death_boundary_unknown',) or any(result.supported_actions)):
            return result
        engine=pages._backing
        raw=engine._raw
        if (raw is not engine._source._current or raw.engine_steps!=frame.engine_steps
                or raw.raw_base[993:1253]!=v[993:1253] or not physical(frame,raw,engine._source._env)):
            return result
        w=fight.r3.ordinary.observer().inspect(engine._source._env)
        if (tuple(m['id'] for m in w['rows'])!=cultists.NAMES or not w['rows'][2]['targetable']
                or w['input']!=2 or w['queue']!=3):
            return result
        pair=cultists.CHECK(frame,w)
        if not pair or pair[1]:
            return result
        values=list(result.state.vector)
        for j in pair[0]:
            off=993+j*52
            if before.state.vector[off:off+3]==v[off:off+3]:
                values[off+10:off+52]=[0]*42
        pages.phase=fight.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(values)),
                               supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    pages._awakened_retain=True
    return owner
