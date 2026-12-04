"""Preserve both original casualties when the leader refills its two initial minion slots."""
from dataclasses import replace
from ..gremlin_leader import session as base
from ..gremlin_setup.session import controls
from ...death_family import session as family
from silent_env.interface import InterfaceMismatch

def original_corpses(last,current,previous_order):
    if (last is None or previous_order!=(1,2,3) or last.state.vector[3:10]!=current.state.vector[3:10]
            or current.engine_steps!=last.engine_steps+1 or current.state.vector[902]!=last.state.vector[902]+1):return None
    prior=family.r3.ordinary.rows(last.state.vector)
    if any(prior[i][0] not in {family.MONSTERS[n]+1 for n in base.GREMLINS}
           or prior[i][1] or prior[i][3] or prior[i][4:10]!=(1,0,0,0,0,0) for i in (1,2)):return None
    return tuple((row[0],0,row[2],0,1,0,0,0,0,0,*([0]*42)) for row in (prior[1],prior[2]))

def validate(f,raw,w):
    rows=family.r3.ordinary.rows(f.state.vector);order=tuple(w['physical_order']);actors=w['rows']
    if (not base.encounter(f.state.vector) or w['steps']!=f.engine_steps or raw.engine_steps!=f.engine_steps
            or raw.raw_base[993:1253]!=f.state.vector[993:1253] or len(actors)!=4 or len(order)!=5
            or sorted(order)!=[-1,-1,1,2,3] or actors[3]['id']!='GREMLIN_LEADER' or order[-1]!=3):return False
    if actors[0]['id']!='INVALID = 0' or actors[0]['hp'] or actors[0]['max'] or actors[0]['targetable']:return False
    return all(m['id'] in (base.GREMLINS if i<3 else {'GREMLIN_LEADER'})
        and (family.MONSTERS[m['id']]+1,m['hp'],m['max'],m['block'])==rows[i][:4]
        and not any(m[k] for k in ('half_dead','escaping','will_escape'))
        and bool(rows[i][6])==m['targetable'] for i,m in enumerate(actors[1:],1))

def attach(owner,engine):
    layer=owner
    if not isinstance(layer,base.Session):raise InterfaceMismatch('Attach to the physical combat rows')
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Expected combat decisions')
    pages=layer.pages
    if getattr(pages,'_gremlin_summons',False) or layer._frame is not None:raise InterfaceMismatch('Install before reset')
    prior=pages._publish;outer=owner._publish
    previous_order=();ghosts=None;projection=None
    def publish(f):
        nonlocal ghosts,projection,previous_order
        last=pages._source;previous=previous_order;previous_order=();projection=None
        result=prior(f);v=f.state.vector
        if not base.encounter(v) or pages._source is not f:
            ghosts=None
            return result
        raw=engine._source._current
        if raw is None or raw is not engine._raw or raw.engine_steps!=f.engine_steps:
            ghosts=None
            return result
        w=family.r3.ordinary.observer().inspect(engine._source._env);order=tuple(w['physical_order']);previous_order=order
        if not validate(f,raw,w):
            ghosts=None
            return result
        if previous!=order or ghosts is None:
            if getattr(pages,'_last_action',None)!=170:
                ghosts=None
                return result
            ghosts=original_corpses(last,f,previous)
        if ghosts is None:return result
        projection=(order,ghosts)
        if (f.done or not w['undecided'] or w['over'] or not w['in_battle']
                or any(w[k] for k in ('has_horn','has_specimen','card_queue','end_queued','turn_ended'))):return result
        if f.page=='SETUP_HAND':
            if w['input']!=2 or not controls(engine,f,raw):return result
            full=not any(v[17:22]);gaps=() if full else ('setup_potion_controls_unverified',)
        elif f.page=='DELEGATED' and not f.action_gaps and f.policy_mask==f.supported_actions:
            hand=w['input']==2 and raw.hand_order.active
            dead={i for i,m in enumerate(w['rows']) if not m['targetable']}
            if not (hand or w['input']==1 and not w['queue']) or not family.checked_bindings(f,raw,engine._source._env,dead,hand):return result
            full=not (hand and raw.hand_order.selected);gaps=() if full else ('additional_hand_replacement_unverified',)
        else:return result
        pages.phase=family.r3.phase.CLEAR
        result=replace(result,supported_actions=f.supported_actions,policy_mask=f.supported_actions if full else None,action_gaps=gaps)
        pages._current=result
        return result
    def project(f):
        stamped=outer(f)
        if projection is None:return stamped
        order,retained=projection;old=iter(retained);v=list(f.state.vector);rows=family.r3.ordinary.rows(v)
        actual=[next(old) if j<0 else rows[j] for j in order]
        v[993:1253]=[x for row in actual for x in row];v[1770]=len(order)
        if any(v[3122:3127]):raise InterfaceMismatch('Unexpected thief purse in Gremlin fight')
        bindings={base.target_id(a,order):a for a,b in enumerate(f.supported_actions) if b}
        if None in bindings or len(bindings)!=sum(f.supported_actions):raise InterfaceMismatch('Invalid summoned target')
        mask=tuple(j in bindings for j in range(len(f.supported_actions)));owner._bindings=bindings
        owner._public=replace(stamped,state=replace(stamped.state,vector=tuple(v)),supported_actions=mask,
                              policy_mask=mask if f.policy_mask is not None else None,action_gaps=f.action_gaps)
        return owner._public
    pages._publish=publish;pages._gremlin_summons=True;owner._publish=project
    return owner
