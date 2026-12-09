"""Keep each Cultist and the temporarily untargetable boss in their original slots."""
from dataclasses import replace
from ..session import fight,NAMES

def paused(frame,w):
    if (not w['in_battle'] or not w['undecided'] or w['over'] or w['input']!=1 or w['steps']!=frame.engine_steps
        or w['physical_order']!=[0,1,2] or any(w[k] for k in ('queue','card_queue','turn_ended','end_queued','has_horn','has_specimen'))
        or tuple(a['id'] for a in w['rows'])!=NAMES):return None
    rows=fight.r3.ordinary.rows(frame.state.vector)
    if any(any(row) for row in rows[3:]):return None
    unavailable=set()
    for i,(a,z) in enumerate(zip(w['rows'],rows)):
        if ((fight.MONSTERS[a['id']]+1,a['hp'],a['max'],a['block'])!=z[:4] or a['max']<=0 or a['escaping'] or a['will_escape']
            or bool(z[6])!=a['targetable'] or bool(z[5])!=a['half_dead'] or a['hp']<0):return None
        if i==2:
            if not a['half_dead'] or a['targetable'] or a['hp'] or not z[4] or z[7] or a['powers'].get('CURIOSITY'):return None
        elif a['half_dead'] or (a['targetable']!=(a['hp']>0)) or bool(z[4])==a['targetable']:return None
        if not a['targetable']:unavailable.add(i)
    return unavailable if w['alive']==3-len(unavailable) else None

def attach(owner):
    node=owner
    while not isinstance(node,fight.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node)),None)
        if node is None:raise RuntimeError('No transition owner')
    pages=node.pages;previous=pages._publish
    if pages._source is not None or getattr(pages,'_awakened_rebirth',False):raise RuntimeError('Install once before reset')
    def publish(frame):
        before=pages._source;out=previous(frame);v=frame.state.vector
        if (before is None or frame.done or frame.page!='DELEGATED' or v[4:9]!=(3,20,9,1,7) or before.state.vector[3:10]!=v[3:10]
            or frame.action_gaps or frame.policy_mask!=frame.supported_actions or out.action_gaps!=('death_boundary_unknown',)
            or any(out.supported_actions) or any(v[17:22])):return out
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=frame.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return out
        w=fight.r3.ordinary.observer().inspect(e._source._env);unavailable=paused(frame,w)
        if not unavailable or not fight.checked_bindings(frame,raw,e._source._env,unavailable,False):return out
        values=list(out.state.vector)
        for j in unavailable-{2}:
            off=993+52*j
            if before.state.vector[off:off+3]==v[off:off+3]:values[off+10:off+52]=[0]*42
        pages.phase=fight.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(values)),supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish;pages._awakened_rebirth=True
    return owner

def unawakened(frame):
    v=frame.state.vector
    if frame.done or v[4:9]!=(3,20,9,1,7):return False
    row=fight.r3.ordinary.rows(v)[2]
    return bool(row[0]==fight.MONSTERS['AWAKENED_ONE']+1 and row[6] and row[fight.STATUS['CURIOSITY']]>0)
