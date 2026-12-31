"""Keep native target order when turn-start poison changes the large slime's move to split."""
from dataclasses import replace
from ...dome import descendants as dc
from silent_env.interface import InterfaceMismatch

def attach(owner,engine):
    layer=owner
    while not isinstance(layer,dc.ordinary.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing combat owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_crossed_split',False):raise InterfaceMismatch('Install before reset')
    older_projection=getattr(pages,'_r7_descendant_order',False);previous=pages._publish
    pending=None
    def publish(f):
        nonlocal pending
        if pending is not None and getattr(engine,'_r7_following_split',None) is pending:
            engine._r7_following_split=None
        before=pages._source;aid=getattr(pages,'_last_action',None);boss=getattr(pages,'_split_boss_row',None)
        result=previous(f);v=f.state.vector
        if (before is None or f.done or f.page not in dc.SCREENS or v[4:9]!=(1,20,9,1,7)
                or before.state.vector[3:8]!=v[3:8] or pages._source is not f):
            pending=None;return result
        raw=engine._raw
        if raw is not engine._source._current or raw.engine_steps!=f.engine_steps or v[993:1253]!=raw.raw_base[993:1253]:return result
        if getattr(engine,'_r7_native_slimes',None):return result
        rows=dc.HOUSE.ROWS(v);types=tuple(r[0] for r in rows)
        if types==(dc.MEDIUM[0],dc.MEDIUM[0],dc.LARGE[1],dc.HOUSE.INVALID,0):side=0
        elif types==(dc.LARGE[0],dc.HOUSE.INVALID,dc.MEDIUM[1],dc.MEDIUM[1],0):side=1
        else:pending=None;return result
        w=dc.ordinary.r3.ordinary.observer().inspect(engine._source._env)
        actors=w['rows']
        if (tuple(w['physical_order'])!=dc.ORDERS[side] or len(actors)!=4 or w['steps']!=f.engine_steps
                or any(w[k] for k in ('has_horn','has_specimen','card_queue','end_queued','turn_ended'))
                or any((m['hp'],m['max'],m['block'])!=r[1:4] or m['targetable']!=bool(r[6]) or
                       m['half_dead'] or m['escaping'] or m['will_escape'] for m,r in zip(actors,rows))):return result
        if pending is None:
            if (aid!=170 or f.engine_steps!=before.engine_steps+1 or not before.supported_actions[170] or
                    before.state.vector[993+104*side]!=dc.LARGE[side]):return result
            parent=dc.HOUSE.ROWS(before.state.vector)[side*2]
            if not 0<parent[1]-parent[dc.base.POISON]<=parent[2]//2<parent[1]:return result
            pending=dc.lineage(before.state.vector,v,before,side,boss)
        if pending is None or pending.side!=side or pending.floor!=v[3] or pending.size!=rows[(0,2)[side]][2]:return result
        engine._r7_following_split=pending
        if f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions or not w['in_battle'] or w['over'] or not w['undecided']:return result
        hand=w['input']==2 and raw.hand_order.active
        dead={j for j,m in enumerate(actors) if not m['targetable']}
        if (not(hand or w['input']==1 and not w['queue']) or any(actors[i]['hp'] or actors[i]['block'] or
                set(actors[i]['powers'])-dc.ordinary.RESIDUAL for i in dead) or
                not dc.ordinary.checked_bindings(f,raw,engine._source._env,dead,hand)):return result
        gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        pages.phase=dc.ordinary.r3.phase.CLEAR
        pages._current=replace(result,supported_actions=f.supported_actions,policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
        return pages._current
    pages._publish=publish;pages._crossed_split=True
    return owner if older_projection else dc.PhysicalRows(owner,engine)
