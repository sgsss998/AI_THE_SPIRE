"""Keep the surviving Automaton targets only after a defeated orb returns its own card."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...death_family import session as family
from ...death_family.thief_rewards.observation.build import build
from ...hand_edges.session import controls
from silent_env.interface import InterfaceMismatch
from .stasis import captured

ORB=family.MONSTERS['BRONZE_ORB']+1
BOSS=family.MONSTERS['BRONZE_AUTOMATON']+1
casualties=_local_dependencies(family.casualties,COMPANIONS={'BRONZE_ORB','BRONZE_AUTOMATON'},VICTIMS={'BRONZE_ORB'},
                              RESIDUAL=family.RESIDUAL|{'STASIS','MINION'})


@lru_cache(maxsize=1)
def returned():
    with TemporaryDirectory() as tmp:
        return build(tmp,Path(__file__).with_name('returned.cpp'),'_r7_bronze_returned')


def attach(owner):
    layer=owner
    while not isinstance(layer,family.r3.TransitionSession):
        layer=next((vars(layer)[k] for k in ('delegate','base','owner') if k in vars(layer)),None)
        if layer is None:raise InterfaceMismatch('Missing combat owner')
    pages=layer.pages
    if layer._frame is not None or getattr(pages,'_returned_orbs',False):raise InterfaceMismatch('Install once before reset')
    prior=pages._publish
    held=();verified=set()
    def publish(f):
        nonlocal held,verified
        old=pages._source;aid=getattr(pages,'_last_action',None);result=prior(f);v=f.state.vector
        if (f.done or v[4:9]!=(2,20,9,1,7) or (v[993],v[1045],v[1097])!=(ORB,BOSS,ORB)):
            held=();verified=set();return result
        e=pages._backing;raw=e._raw
        previous=held;held=()
        if (pages._source is not f or raw is not e._source._current or raw.engine_steps!=f.engine_steps
                or raw.raw_base[993:1253]!=v[993:1253]):return result
        held=captured(e,f)
        if old is None or not previous or old.state.vector[3:9]!=v[3:9]:return result
        w=family.r3.ordinary.observer().inspect(e._source._env);found=casualties(f,w)
        if not found:return result
        dead,escaped=found
        if escaped or not set(dead)<={0,2}:return result
        for physical in dead:
            if physical in verified:continue
            start=993+52*physical
            if old.state.vector[start+1]<=0:continue
            slot=(physical//2)*8;card=previous[slot:slot+8]
            if 'STASIS' in w['rows'][physical]['powers']:
                if (not card[0] or not isinstance(aid,int) or not 0<=aid<60 or old.state.vector[903]>=10
                        or not returned().hand(e._source._env,f.engine_steps,card[0],card[1],card[7])):continue
            elif card[0]:continue
            verified.add(physical)
        if verified!=set(dead):return result
        if f.page=='SETUP_HAND':
            if w['input']!=2 or not controls(e,f,raw):return result
            gaps=('setup_potion_controls_unverified',) if any(v[17:22]) else ()
        elif f.page=='DELEGATED' and not f.action_gaps and f.policy_mask==f.supported_actions:
            hand=w['input']==2 and raw.hand_order.active
            if not (hand or w['input']==1 and not w['queue']) or not family.checked_bindings(f,raw,e._source._env,set(dead),hand):return result
            gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        else:return result
        out=list(result.state.vector)
        for j in dead:
            pos=993+52*j
            if old.state.vector[pos+1]==0:out[pos+10:pos+52]=[0]*42
        pages.phase=family.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(out)),supported_actions=f.supported_actions,
                              policy_mask=None if gaps else f.supported_actions,action_gaps=gaps)
        return pages._current
    pages._publish=publish;pages._returned_orbs=True
    return owner
