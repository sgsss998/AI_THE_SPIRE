"""Publish settled live targets for the City encounter containing a Parasite and a Fungi Beast."""
from dataclasses import replace
from ...death_family import session as family
from ...fungi import session as fungi
from silent_env.interface import InterfaceMismatch

PARASITE=family.MONSTERS["SHELLED_PARASITE"]+1
FUNGI=family.MONSTERS["FUNGI_BEAST"]+1

def corpse(frame,source):
    actors=source['rows'];rows=family.r3.ordinary.rows(frame.state.vector)
    if (not source['in_battle'] or not source['undecided'] or source['over'] or source['steps']!=frame.engine_steps
        or source['alive']!=1 or source['physical_order']!=[0,1] or [m['id'] for m in actors]!=['SHELLED_PARASITE','FUNGI_BEAST']
        or any(source[k] for k in ('card_queue','turn_ended','end_queued','has_horn','has_specimen'))
        or any(any(r) for r in rows[2:])):return False
    for m,r in zip(actors,rows):
        if (r[:4]!=(family.MONSTERS[m['id']]+1,m['hp'],m['max'],m['block']) or bool(r[6])!=m['targetable']
            or any(m[k] for k in ('half_dead','escaping','will_escape'))):return False
    live,dead=actors;r=rows[1];powers=dead['powers']
    return (live['hp']>0 and live['targetable'] and not rows[0][4] and not dead['hp'] and not dead['block']
            and not dead['targetable'] and r[4:10]==(1,0,0,0,0,0) and powers.get('SPORE_CLOUD')==2
            and not (set(powers)-fungi.POWER_FIELDS.keys())
            and all(powers.get(k,0)==r[i] for k,i in fungi.POWER_FIELDS.items())
            and not any(r[i] for i in range(10,52) if i not in fungi.POWER_FIELDS.values()))

def attach(session):
    layer=session
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','owner','base') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing battle decisions')
    pages=layer.pages
    if getattr(pages,'_fungal_parasite',False) or layer._frame is not None:raise InterfaceMismatch('Install before reset')
    previous=pages._publish
    def publish(f):
        before=pages._source;result=previous(f);v=f.state.vector
        if (v[4:8]!=(2,20,9,1) or v[993]!=PARASITE or v[1045]!=FUNGI or v[1046]!=0
                or before is None or before.state.vector[3:6]!=v[3:6] or f.page!='DELEGATED'):return result
        old=before.state.vector
        same=(old[993]==PARASITE and old[1045]==FUNGI and old[995]==v[995] and old[1047]==v[1047])
        if not same:return result
        e=pages._backing;kernel=e._source._env;raw=e._source._current
        if f.done and kernel.lost:
            if old[1046]==0:
                vector=list(result.state.vector)
                for i in fungi.POWER_FIELDS.values():vector[1045+i]=0
                result=replace(result,state=replace(result.state,vector=tuple(vector)));pages._current=result
            return result
        if (f.action_gaps or f.policy_mask!=f.supported_actions or raw is not e._raw or pages._source is not f
                or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]):return result
        w=family.r3.ordinary.observer().inspect(kernel)
        if not corpse(f,w):return result
        hand=w['input']==2 and raw.hand_order.active
        if not hand and not (w['input']==1 and not w['queue']):return result
        if not family.checked_bindings(f,raw,kernel,{1},hand):return result
        out=list(result.state.vector)
        if old[1046]==0:
            for i in fungi.POWER_FIELDS.values():out[1045+i]=0
        pages.phase=family.r3.phase.CLEAR
        partial=hand and raw.hand_order.selected
        result=replace(result,state=replace(result.state,vector=tuple(out)),supported_actions=f.supported_actions,
                       policy_mask=None if partial else f.policy_mask,action_gaps=('additional_hand_replacement_unverified',) if partial else ())
        pages._current=result
        return result
    pages._publish=publish;pages._fungal_parasite=True
    return session
