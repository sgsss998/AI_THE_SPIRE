"""Resolve the original damage types at the end of Slime Boss's split turn."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from ..combat_edges.last_stops.poison_split import session as poison
from ..deep_state.hourglass_shapes.session import HOURGLASS

family=poison.ordinary
boss=poison.base
VULNERABLE=family.STATUS['VULNERABLE']
PLAYER=next(b for b in family.schema()['base_blocks'] if b['name']=='player')
FUMES=PLAYER['offset']+next(i for i,f in enumerate(PLAYER['fields']) if f['name']=='status_noxious_fumes')


def receipt(before,frame,action):
    a,b=before.state.vector,frame.state.vector
    m=boss.ROWS(a)[0]
    if (action!=170 or m[0]!=boss.PARENT or m[poison.POISON]<=0 or m[7]!=boss.SPLIT_INTENT or
            any(m[k] for k in range(10,52) if k not in (poison.POISON,poison.WEAK,VULNERABLE))):
        return None
    born=m[1]-m[poison.POISON]
    thorns=3*int(HOURGLASS in b[32:112:2])
    fumes=int(b[FUMES])
    if (not (m[VULNERABLE] or thorns) or a[FUMES]!=fumes or a[32:112]!=b[32:112]
            or not 0<born<=m[2]//2 or not 0<=fumes or born<=thorns):
        return None
    rows=boss.ROWS(b)
    for z,kind in zip((rows[0],rows[2]),boss.CHILDREN):
        if (z[:7]!=(kind,born-thorns,born,0,0,0,1) or z[poison.POISON]!=fumes
                or any(z[j] for j in range(10,52) if j!=poison.POISON)):
            return None
    # Verify the instant of spawning under the existing physical lineage receipt.
    av=list(a);av[994]=born
    bv=list(b)
    for pos in (993,1097):bv[pos+1]=born
    first=replace(before,state=replace(before.state,vector=tuple(av)))
    spawned=replace(frame,state=replace(frame.state,vector=tuple(bv)))
    return boss.split_receipt(first,spawned,None,action)


def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('No physical combat session')
    pages=layer.pages
    if pages._source is not None or getattr(pages,'_r7_turn_start_split',False):
        raise InterfaceMismatch('Attach once before reset')
    previous=pages._publish
    def publish(frame):
        before=pages._source;result=previous(frame)
        if not before or frame.done or getattr(pages,'_split_boss_row',None):
            return result
        mark=receipt(before,frame,getattr(pages,'_last_action',None))
        if not mark:return result
        e=pages._backing;raw=e._raw;v=frame.state.vector
        if raw is not e._source._current or raw.engine_steps!=frame.engine_steps or v[993:1253]!=raw.raw_base[993:1253]:
            return result
        w=family.r3.ordinary.observer().inspect(e._source._env)
        if (not w['in_battle'] or not w['undecided'] or w['alive']!=2 or w['steps']!=frame.engine_steps or w['input']!=1 or
                w['physical_order']!=[0,-1,2] or any(w[k] for k in ('over','queue','card_queue','end_queued','turn_ended','has_horn','has_specimen'))):
            return result
        for i,(m,kind) in enumerate(zip(w['rows'],('SPIKE_SLIME_L','INVALID = 0','ACID_SLIME_L'),strict=True)):
            z=boss.ROWS(v)[i]
            if (m['id']!=kind or (m['hp'],m['max'],m['block'])!=z[1:4] or m['targetable']!=bool(z[6])
                    or m['powers']!=({'POISON':v[FUMES]} if i!=1 and v[FUMES] else {})
                    or any(m[k] for k in ('half_dead','escaping','will_escape'))):
                return result
        if frame.action_gaps or frame.policy_mask!=frame.supported_actions or not family.checked_bindings(frame,raw,e._source._env,{1},False):
            return result
        values=list(result.state.vector);values[1045:1097]=mark[1]
        pages._split_boss_row=mark;pages.phase=family.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(values)),
                               supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish;pages._r7_turn_start_split=True
    return owner
