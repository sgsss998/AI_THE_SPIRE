"""Retain legal controls after a witnessed front-row death in two City pairs."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from ..city_parties.session import inspector
from ...death_family import session as family

BIRD=('BYRD','CHOSEN')
SHELL=('SHELLED_PARASITE','FUNGI_BEAST')
FAMILIES={tuple(family.MONSTERS[x]+1 for x in k):inspector(k,[k[0]],extra)
          for k,extra in ((BIRD,('CORPSE_EXPLOSION','FLIGHT')),(SHELL,('PLATED_ARMOR',)))}
BIRD_ID=family.MONSTERS['BYRD']+1
BOMB=family.STATUS['CORPSE_EXPLOSION']

def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[key] for key in ('delegate','base','owner') if key in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing battle owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_city_front_drop',False):raise InterfaceMismatch('Install before reset')
    previous=pages._publish;witnessed=None
    def publish(f):
        nonlocal witnessed
        before=pages._source;aid=getattr(pages,'_last_action',None);result=previous(f);v=f.state.vector
        if (before is None or f.done or v[4:9]!=(2,20,9,1,5) or before.state.vector[3:9]!=v[3:9]):
            witnessed=None;return result
        rows=family.r3.ordinary.rows(v);actors=tuple(r[0] for r in rows if r[0]);rule=FAMILIES.get(actors)
        if not rule or rows[0][1] or f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions:return result
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return result
        w=family.r3.ordinary.observer().inspect(e._source._env)
        if rule(f,w)!=([0],[]):return result
        prior=family.r3.ordinary.rows(before.state.vector)
        identity=(v[3],actors,rows[0][2],rows[1][2])
        if witnessed!=identity:
            if (not isinstance(aid,int) or not 0<=aid<20 or prior[0][1]<=0 or
                    any((p[0],p[2])!=(r[0],r[2]) for p,r in zip(prior[:2],rows[:2]))):return result
            if actors[0]==BIRD_ID:
                charge=prior[0][BOMB]
                if (charge<=0 or w['queue'] or rows[1][1]!=prior[1][1]-max(0,prior[0][2]*charge-prior[1][3])
                        or rows[1][3]!=max(0,prior[1][3]-prior[0][2]*charge)):return result
            else:
                if rows[1][1:4]!=prior[1][1:4]:return result
            witnessed=identity
        hand=w['input']==2 and raw.hand_order.active
        if not (hand or w['input']==1 and not w['queue']) or not family.checked_bindings(f,raw,e._source._env,{0},hand):return result
        out=list(result.state.vector)
        if not prior[0][1]:out[1003:1045]=[0]*42
        partial=hand and bool(raw.hand_order.selected);pages.phase=family.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(out)),supported_actions=f.supported_actions,
                               policy_mask=None if partial else f.supported_actions,
                               action_gaps=('additional_hand_replacement_unverified',) if partial else ())
        return pages._current
    pages._publish=publish;pages._city_front_drop=True
    return owner
