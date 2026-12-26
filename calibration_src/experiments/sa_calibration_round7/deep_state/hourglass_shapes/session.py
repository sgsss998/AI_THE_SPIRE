"""Witness a three-damage Mercury Hourglass kill independently from the poison tick."""
from dataclasses import replace
from ..guardian_shapes import session as prior
from ..city_parties.session import inspector
from ...death_family import session as family
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema

HOURGLASS=schema()['enums']['RelicId']['MERCURY_HOURGLASS']+1
check=inspector(prior.types,prior.types,('CORPSE_EXPLOSION','BARRICADE','ARTIFACT'))
POISON=family.STATUS['POISON'];BOMB=family.STATUS['CORPSE_EXPLOSION']

def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[key] for key in ('delegate','base','owner') if key in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing battle owner')
    pages=layer.pages;old=pages._publish
    if pages._source is not None:raise InterfaceMismatch('Install before reset')
    identity=None;witnessed=set()
    def publish(f):
        nonlocal identity,witnessed
        before=pages._source;action=getattr(pages,'_last_action',None);prior_f=old(f);v=f.state.vector
        if before is None or f.done or v[4:9]!=(3,20,9,1,5) or HOURGLASS not in v[32:112:2] or before.state.vector[3:8]!=v[3:8]:
            identity=None;witnessed=set();return prior_f
        if HOURGLASS not in before.state.vector[32:112:2] or f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions:return prior_f
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return prior_f
        w=family.r3.ordinary.observer().inspect(e._source._env);result=check(f,w)
        if not result or result[1]:return prior_f
        rows=family.r3.ordinary.rows(v);oldrows=family.r3.ordinary.rows(before.state.vector)
        tag=(v[3],tuple((m[0],m[2]) for m in rows))
        if identity!=tag:identity=tag;witnessed=set()
        dead=set(result[0])
        if not witnessed:
            if action!=170 or before.engine_steps+1!=f.engine_steps or before.state.vector[902]+1!=v[902]:return prior_f
            new={i for i in dead if oldrows[i][1]>0}
            if len(new)!=1:return prior_f
            killed=next(iter(new));z=oldrows[killed]
            if (z[0]!=family.MONSTERS['SPIKER']+1 or z[3] or z[POISON] or z[BOMB] or not 0<z[1]<=3 or
                    any((a[0],a[2])!=(b[0],b[2]) for a,b in zip(oldrows,rows))):return prior_f
            if any(r[1]!=oldrows[i][1]-oldrows[i][POISON]-3 or oldrows[i][3] or r[3] for i,r in enumerate(rows) if r[1]>0):return prior_f
            witnessed=dead
        if dead!=witnessed:return prior_f
        hand=w['input']==2 and raw.hand_order.active
        if not (hand or w['input']==1 and not w['queue']) or not family.checked_bindings(f,raw,e._source._env,dead,hand):return prior_f
        values=list(prior_f.state.vector)
        for i in dead:
            if oldrows[i][1]==0:values[1003+52*i:1045+52*i]=[0]*42
        gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(prior_f,state=replace(prior_f.state,vector=tuple(values)),supported_actions=f.supported_actions,
                               policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
        return pages._current
    pages._publish=publish;return owner
