"""Identify the lethal hit itself and the exact target of the original Angry/Strength trigger."""
from dataclasses import replace
from pathlib import Path
from functools import lru_cache
from tempfile import TemporaryDirectory
from ...death_family.thief_rewards.observation.build import build
from ...death_family import session as battle
from ..death_causes import blast
from ..following_combat.session import decision_pages
from ..gremlin_thieves import rules
from ..gremlin_thieves.session import separate
from ...combat_edges.last_stops.choices.session import probe

HERE=Path(__file__).resolve().parent
MAD=battle.MONSTERS['MAD_GREMLIN']+1
ANGRY=battle.STATUS['ANGRY'];STRENGTH=battle.STATUS['STRENGTH']
@lru_cache(maxsize=1)
def observer():
    with TemporaryDirectory() as d:return build(d,HERE/'actions.cpp','_r7_anger_actions')

def correction(history):
    if len(history)<2 or history[0][1][0]<=0:return None
    previous=history[0][1]
    for _,row in history[1:]:
        hp,block,strength,angry,poison,choke,eligible=previous
        if hp<=0 or angry<=0 or row[3]!=angry or row[0]>hp:return None
        if row[0]==0 and not row[6]:
            gain=row[2]-strength
            if gain not in (0,angry):return None
            return strength
        previous=row
    return None

def attach(owner):
    pages=decision_pages(owner);prior=pages._publish;e=pages._backing
    recent=None;identity=None;confirmed={}
    def publish(frame):
        nonlocal recent,identity,confirmed
        before=pages._source;previous=recent;recent=None;out=prior(frame)
        v=frame.state.vector
        if (frame.done or frame.page!='DELEGATED' or v[5:8]!=(20,9,1) or MAD not in v[993:1253:52]):
            identity=None;confirmed={};return out
        raw=e._raw;env=e._source._env
        if (raw is not e._source._current or raw.engine_steps!=frame.engine_steps or v[993:1253]!=raw.raw_base[993:1253]):
            confirmed={};return out
        physical=battle.r3.ordinary.observer().inspect(env);actors=physical['rows'];n=len(actors)
        key=(v[3:10],tuple((m['id'],m['max']) for m in actors))
        if key!=identity:identity=key;confirmed={}
        if (not 2<=n<=5 or physical['physical_order']!=list(range(n)) or
                any(m['id'] not in rules.GREMLINS or m['half_dead'] or m['escaping'] or m['will_escape'] for m in actors)):
            confirmed={};return out
        alive=[j for j,a in enumerate(actors) if a['id']=='MAD_GREMLIN' and a['targetable'] and a['hp']>0 and a['powers'].get('ANGRY',0)>0]
        if alive:recent=(frame,key,alive,env.clone(),{b.policy_id:b.simulator_id for b in raw.bindings})
        split=separate(frame,physical)
        if not split or split[1]:return out
        dead=set(split[0])
        if any(actors[j]['powers'].get('CORPSE_EXPLOSION') for j in dead):return out
        retired={j for j in dead if actors[j]['id']=='MAD_GREMLIN' and actors[j]['powers'].get('ANGRY',0)}
        oldrows=battle.r3.ordinary.rows(before.state.vector) if before else ()
        if previous and before is previous[0] and previous[1]==key and frame.engine_steps==before.engine_steps+1:
            action=previous[4].get(getattr(pages,'_last_action',None))
            newly=retired.intersection(previous[2])
            if action is not None:
                for j in newly:
                    control=previous[3].clone();history=observer().trace(control,action,j)
                    strength=correction(history)
                    if (strength is not None and tuple(control.observe())==raw.raw_base and blast.counter().same_streams(control,env)
                            and probe().cards(control,control.steps)==probe().cards(env,env.steps)):
                        confirmed[j]=strength
        if (not retired or not retired.issubset(confirmed) or out.action_gaps!=('death_boundary_unknown',)
                or frame.action_gaps or frame.policy_mask!=frame.supported_actions or not before):return out
        hand=physical['input']==2 and raw.hand_order.active and not raw.hand_order.selected
        if not hand and (physical['input']!=1 or physical['queue']):return out
        if not battle.checked_bindings(frame,raw,env,dead,hand):return out
        state=list(out.state.vector)
        for j in dead:
            at=993+52*j
            if oldrows[j][1]<=0:state[at+10:at+52]=[0]*42
            elif j in confirmed:state[at+STRENGTH]=confirmed[j]
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(state)),supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
