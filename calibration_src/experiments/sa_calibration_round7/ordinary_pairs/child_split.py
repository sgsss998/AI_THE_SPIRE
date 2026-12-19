"""Account for the start-of-turn relic damage that follows a large slime's split."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from ..dome import descendants as original
from ..selection_inventory import belt
from . import poisoned_boss as first

def held_discard(f,out,pages,engine,mark):
    raw=engine._raw
    selection=raw.choice_metadata['selection']
    if (out.action_gaps!=('death_boundary_unknown',) or f.page!='DELEGATED' or
            f.action_gaps!=(belt.GAP,) or not raw.hand_order.active or selection['task_name']!='DISCARD' or
            not selection['multi_task'] or not selection['combat_select_active'] or not 1<=selection['pick_count']<=3):
        return out
    v=f.state.vector
    holders={i:belt.POT.get(int(x)) for i,x in enumerate(v[17:22]) if x}
    if len(holders)!=1 or list(holders.values())!=['GAMBLERS_BREW']:
        return out
    physical={b.policy_id for b in raw.bindings}
    avail={a for a,bit in enumerate(f.supported_actions) if bit}
    drops={105+i for i in holders}
    if avail!=physical|drops or drops & physical or mark.floor!=v[3]:
        return out
    env=engine._source._env
    w=original.ordinary.r3.ordinary.observer().inspect(env)
    if (tuple(w['physical_order'])!=original.ORDERS[mark.side] or w['input']!=2 or w['steps']!=f.engine_steps
            or w['over'] or not w['undecided'] or w['card_queue'] or w['end_queued'] or w['turn_ended']):
        return out
    view=replace(f,supported_actions=tuple(i in physical for i in range(len(f.supported_actions))))
    if not original.ordinary.checked_bindings(view,raw,env,{i for i,m in enumerate(w['rows']) if not m['targetable']},True):
        return out
    pages.phase=original.ordinary.r3.phase.CLEAR
    pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=None,action_gaps=f.action_gaps)
    return pages._current

def lineage(a,b,boss,side):
    rows=original.HOUSE.ROWS(a)
    after=original.HOUSE.ROWS(b)
    i=2*side
    parent=rows[i]
    other=rows[2-i]
    childslots=(0,1) if side==0 else (2,3)
    otherpos=2-i
    if (not boss or first.HOURGLASS not in b[32:112:2] or a[32:112]!=b[32:112]
            or a[first.FUMES]!=b[first.FUMES] or a[902]+1!=b[902] or
            parent[0]!=original.LARGE[side] or other[0]!=original.LARGE[1-side]):
        return None
    poison=original.base.POISON
    born=parent[1]-parent[poison]
    if not 3<born<=parent[2]//2 or other[1]<=other[poison]+3:
        return None
    f=int(b[first.FUMES])
    if any(after[k][:7]!=(original.MEDIUM[side],born-3,born,0,0,0,1) or after[k][poison]!=f or
           any(after[k][j] for j in range(10,52) if j!=poison) for k in childslots):
        return None
    live=after[otherpos]
    if (live[:7]!=(other[0],other[1]-other[poison]-3,other[2],0,0,0,1) or
            live[poison]!=max(0,other[poison]-1)+f or parent[3] or other[3]):
        return None
    adjusted=list(b)
    for k in (*childslots,otherpos):
        adjusted[994+52*k]+=3
    return original.lineage(a,tuple(adjusted),None,side,boss)

def attach(owner,engine):
    layer=owner
    while not isinstance(layer,original.ordinary.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing combat state publisher')
    pages=layer.pages
    if pages._source is not None or not getattr(pages,'_r7_descendant_order',False):
        raise InterfaceMismatch('Existing physical slime projection must attach before reset')
    previous=pages._publish
    mark=None
    def publish(f):
        nonlocal mark
        before=pages._source
        boss=getattr(pages,'_split_boss_row',None)
        out=previous(f)
        v=f.state.vector
        if before is None or f.done or f.page not in original.SCREENS or v[4:9]!=(1,20,9,1,7):
            mark=None
            return out
        raw=engine._raw
        if (raw is not engine._source._current or raw.engine_steps!=f.engine_steps or v[993:1253]!=raw.raw_base[993:1253]
                or getattr(engine,'_r7_native_slimes',None)):
            mark=None
            return out
        earlier=getattr(engine,'_r7_following_split',None)
        if earlier is not None:
            mark=None
            return held_discard(f,out,pages,engine,earlier)
        rows=original.HOUSE.ROWS(v)
        ids=tuple(z[0] for z in rows)
        if ids==(original.MEDIUM[0],original.MEDIUM[0],original.LARGE[1],original.HOUSE.INVALID,0):side=0
        elif ids==(original.LARGE[0],original.HOUSE.INVALID,original.MEDIUM[1],original.MEDIUM[1],0):side=1
        else:
            mark=None
            return out
        w=original.ordinary.r3.ordinary.observer().inspect(engine._source._env)
        if (tuple(w['physical_order'])!=original.ORDERS[side] or len(w['rows'])!=4 or w['steps']!=f.engine_steps or
                any(w[k] for k in ('has_horn','has_specimen','card_queue','end_queued','turn_ended','over')) or
                not w['in_battle'] or not w['undecided'] or
                any((m['hp'],m['max'],m['block'])!=z[1:4] or m['targetable']!=bool(z[6]) or
                    m['half_dead'] or m['escaping'] or m['will_escape'] for m,z in zip(w['rows'],rows))):
            mark=None
            return out
        if not mark:
            if getattr(pages,'_last_action',None)!=170 or f.engine_steps!=before.engine_steps+1 or not before.supported_actions[170]:
                return out
            mark=lineage(before.state.vector,v,boss,side)
        if not mark or mark.side!=side or mark.floor!=v[3] or mark.size!=rows[(0,2)[side]][2]:
            mark=None
            return out
        engine._r7_following_split=mark
        if f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions or w['input']!=1 or w['queue']:
            return out
        dead={i for i,r in enumerate(w['rows']) if not r['targetable']}
        if (any(rows[i][1] or rows[i][3] or set(w['rows'][i]['powers'])-original.ordinary.RESIDUAL for i in dead)
                or not original.ordinary.checked_bindings(f,raw,engine._source._env,dead,False)):
            return out
        pages.phase=original.ordinary.r3.phase.CLEAR
        pages._current=replace(out,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
