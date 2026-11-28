"""Retain the original surviving targets in the slaver trio and after a Byrd dies beside a Chosen."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...death_family import session as family
from ...hand_edges.session import controls
from ...combat_edges.residual.session import potion_offer
from silent_env.interface import InterfaceMismatch

SLAVERS=('BLUE_SLAVER','TASKMASTER','RED_SLAVER')
BIRDS=('BYRD','CHOSEN')
def inspector(names,victims,residual=()):
    return _local_dependencies(family.casualties,COMPANIONS=set(names),VICTIMS=set(victims),RESIDUAL=family.RESIDUAL|set(residual))

RULES={tuple(family.MONSTERS[n]+1 for n in SLAVERS):inspector(SLAVERS,SLAVERS),
       tuple(family.MONSTERS[n]+1 for n in BIRDS):inspector(BIRDS,['BYRD'],['FLIGHT'])}


def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing combat owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_city_parties',False):raise InterfaceMismatch('Install once before reset')
    previous=pages._publish
    def publish(f):
        last=pages._source;aid=getattr(pages,'_last_action',None);result=previous(f);v=f.state.vector
        if (last is None or f.done or v[4:8]!=(2,20,9,1) or last.state.vector[3:8]!=v[3:8]
                or f.page not in ('DELEGATED','SETUP_HAND') or pages._source is not f):return result
        e=pages._backing;raw=e._raw
        rows=family.r3.ordinary.rows(v);actors=tuple(row[0] for row in rows if row[0])
        rule=RULES.get(actors)
        if (not rule or all(row[1]>0 for row in rows if row[0]) or raw is not e._source._current or
                raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]):return result
        w=family.r3.ordinary.observer().inspect(e._source._env);found=rule(f,w)
        if not found or found[1]:return result
        dead=set(found[0])
        if f.page=='SETUP_HAND':
            if w['input']!=2 or not controls(e,f,raw):return result
            gaps=('setup_potion_controls_unverified',) if any(v[17:22]) else ()
        else:
            if f.action_gaps or f.policy_mask!=f.supported_actions:return result
            hand=w['input']==2 and raw.hand_order.active
            offer=w['input']==2 and not w['queue'] and potion_offer(last,aid,f,raw,e._source._backend)
            if not (offer or (hand or w['input']==1 and not w['queue']) and family.checked_bindings(f,raw,e._source._env,dead,hand)):return result
            gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        values=list(result.state.vector)
        for j in dead:
            i=993+52*j
            if last.state.vector[i+1]==0:values[i+10:i+52]=[0]*42
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(values)),supported_actions=f.supported_actions,
                              policy_mask=None if gaps else f.supported_actions,action_gaps=gaps)
        return pages._current
    pages._publish=publish;pages._city_parties=True
    return owner
