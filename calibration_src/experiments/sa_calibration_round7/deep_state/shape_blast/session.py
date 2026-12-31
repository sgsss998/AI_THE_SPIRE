"""Preserve original shape targets after a witnessed Corpse Explosion, including block."""
from dataclasses import replace
from ..guardian_shapes.session import types
from ..city_parties.session import inspector
from ...death_family import session as family
from silent_env.interface import InterfaceMismatch

rule=inspector(types,types,('BARRICADE','ARTIFACT','CORPSE_EXPLOSION'))
EXPLODER=family.MONSTERS['EXPLODER']+1
BOMB=family.STATUS['CORPSE_EXPLOSION']

def attach(owner):
    node=owner
    while not isinstance(node,family.r3.TransitionSession):
        node=next((vars(node)[k] for k in ('delegate','base','owner') if k in vars(node)),None)
        if node is None:raise InterfaceMismatch('Missing battle owner')
    pages=node.pages;old=pages._publish;record=None
    if pages._source is not None:raise InterfaceMismatch('Install before reset')
    def show(f):
        nonlocal record
        previous=pages._source;a=getattr(pages,'_last_action',None);out=old(f);v=f.state.vector
        if previous is None or f.done or v[4:9]!=(3,20,9,1,5) or previous.state.vector[3:8]!=v[3:8]:
            record=None;return out
        if f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions:return out
        e=pages._backing;raw=e._raw
        if raw is not e._source._current or raw.engine_steps!=f.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:return out
        w=family.r3.ordinary.observer().inspect(e._source._env);pair=rule(f,w)
        if not pair or pair[1]:return out
        dead=tuple(pair[0]);current=family.r3.ordinary.rows(v);prior=family.r3.ordinary.rows(previous.state.vector)
        tag=(v[3],tuple((r[0],r[2]) for r in current),dead)
        if (record is not None and record[:2]==tag[:2] and set(record[2])<set(dead) and a==170
                and previous.engine_steps+1==f.engine_steps and previous.state.vector[902]+1==v[902]):
            newcomers=set(dead)-set(record[2])
            if all(0<prior[i][1]<=prior[i][family.STATUS['POISON']] and not prior[i][BOMB]
                   and (current[i][0],current[i][2])==(prior[i][0],prior[i][2]) for i in newcomers):
                record=tag
        if record!=tag:
            if len(dead)!=1 or not isinstance(a,int) or not 10<=a<60:return out
            target=(a-10)//10;victim=prior[target]
            if dead!=(target,) or victim[0]!=EXPLODER or victim[BOMB]<=0 or victim[1]<=0:return out
            damage=victim[2]*victim[BOMB]
            for i,(p,g) in enumerate(zip(prior,current)):
                if (p[0],p[2])!=(g[0],g[2]):return out
                if i==target or not p[0]:continue
                if p[1]<=0 or (g[1],g[3])!=(p[1]-max(0,damage-p[3]),max(0,p[3]-damage)):return out
            record=tag
        hand=w['input']==2 and raw.hand_order.active
        if not(hand or w['input']==1 and not w['queue']) or not family.checked_bindings(f,raw,e._source._env,set(dead),hand):return out
        values=list(out.state.vector)
        for i in dead:
            if not prior[i][1]:values[1003+52*i:1045+52*i]=[0]*42
        gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        pages.phase=family.r3.phase.CLEAR;pages._current=replace(out,state=replace(out.state,vector=tuple(values)),supported_actions=f.supported_actions,
                policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
        return pages._current
    pages._publish=show;return owner
