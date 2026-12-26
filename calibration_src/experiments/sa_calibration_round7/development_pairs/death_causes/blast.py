"""Isolate a lethal Corpse Explosion from other effects during the same physical command."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..following_combat.session import decision_pages, CARDS
from ..gremlin_thieves.probe import FIELD
from ...combat_edges.last_stops.choices.session import probe
from ...death_family import session as battle
from ...death_family.thief_rewards.observation.build import build

ALLOWED = battle.COMPANIONS | {'CENTURION','MYSTIC','EXPLODER'}
FIRST = {battle.MONSTERS[name]+1 for name in ALLOWED}
CE=battle.STATUS['CORPSE_EXPLOSION']
CURL=battle.STATUS['CURL_UP']
@lru_cache
def counter():
    with TemporaryDirectory() as d:
        return build(d,Path(__file__).with_name('counter.cpp'),'_r7_explosion_counter')

def receipt(before,after,live,copy,target,move):
    if move is None or not copy.is_valid(move):
        return
    old=battle.r3.ordinary.rows(before.state.vector)
    now=battle.r3.ordinary.rows(after.state.vector)
    stacks=int(old[target][CE]);blast=int(old[target][2])*stacks
    if not old[target][6] or not stacks or now[target][1] or now[target][6]:return
    control=copy.clone()
    counter().without_blast(copy,control,target,stacks)
    if not control.step(move):return
    if (not counter().same_streams(live,control) or
            probe().cards(live,live.steps)!=probe().cards(control,control.steps)):
        return
    alternate=list(control.observe());actual=list(live.observe())
    if alternate[:993]!=list(actual[:993]) or alternate[1253:]!=list(actual[1253:len(alternate)]):return
    base=battle.r3.ordinary.rows(alternate);turn=actual[902]>before.state.vector[902]
    expected=list(alternate);res=[]
    for j,(o,n,c) in enumerate(zip(old,now,base)):
        at=993+52*j
        if j==target:
            if c[1]!=0 or c[6]:return
            expected[at+CE]=stacks
        elif c[6] and c[1]>0:
            # Earlier survivors have acted; later survivors can still lose their prior block
            # before taking their turn. All non-damage fields must match the untouched run.
            defence=int(o[3]) if turn and j>target else int(c[3])
            hp=int(c[1])-max(0,blast-defence)
            if hp<=0:return
            block=int(c[3]) if turn and j>target else max(0,int(c[3])-blast)
            expected[at+1:at+2]=[hp];expected[at+3]=block
            res.append((j,defence,hp,block))
    if not res or expected!=list(actual[:len(expected)]):return
    return dict(victim=target,maximum=int(old[target][2]),stacks=stacks,damage=blast,
                physical_survivors=res,turn_advanced=turn,independent_rows=base)

def lethal_curl(before, after, action, target):
    """A first lethal normal hit cannot schedule the original Curl Up block gain."""
    if type(action) is not int or not 10 <= action < 60 or (action-10)//10 != target:
        return False
    v=before.state.vector
    old=battle.r3.ordinary.rows(v)[target]
    new=battle.r3.ordinary.rows(after.state.vector)[target]
    if (old[0] not in {battle.MONSTERS['RED_LOUSE']+1,battle.MONSTERS['GREEN_LOUSE']+1}
            or old[3] or old[CURL]<=0 or new[CURL] or new[3]!=old[CURL] or new[1]!=0):
        return False
    card=1253+6*(action%10)
    # A guaranteed minimum for the first hit, before optional positive damage modifiers.
    base={CARDS['EVISCERATE']+1:(7,9),CARDS['STRIKE_GREEN']+1:(6,9)}.get(v[card])
    if not base or v[FIELD['status_weak']] or v[FIELD['status_strength']]<0:
        return False
    return old[1]<=base[int(bool(v[card+1]))]+v[FIELD['status_strength']]

def attach(owner):
    pages=decision_pages(owner);previous=pages._publish;e=pages._backing
    preceding=None;settled=None
    def publish(frame):
        nonlocal preceding,settled
        prior=preceding;preceding=None
        before=pages._source;out=previous(frame);v=frame.state.vector
        if frame.done or frame.page!='DELEGATED' or v[5:8]!=(20,9,1) or v[993] not in FIRST:
            settled=None;return out
        raw=e._raw;env=e._source._env
        if raw is not e._source._current or raw.engine_steps!=frame.engine_steps or raw.raw_base[993:1253]!=v[993:1253]:
            settled=None;return out
        rows=battle.r3.ordinary.rows(v)
        active=[j for j,row in enumerate(rows) if row[6] and row[CE]>0]
        if not active and settled is None and prior is None:return out
        w=battle.r3.ordinary.observer().inspect(env);actors=w['rows'];n=len(actors)
        key=(v[3:10],tuple((m['id'],m['max']) for m in actors))
        if settled is not None and settled[0]!=key:settled=None
        if (w['physical_order']!=list(range(n)) or not 2<=n<=5 or any(m['id'] not in ALLOWED or m['escaping'] or m['half_dead'] or m['will_escape'] for m in actors)):
            settled=None;return out
        if active:preceding=(frame,env.clone(),dict((b.policy_id,b.simulator_id) for b in raw.bindings),key,active)
        dead=tuple(j for j,r in enumerate(rows[:n]) if r[1]==0 and r[4] and not r[6])
        if not dead or n-len(dead)!=w['alive']:return out
        if prior and prior[0] is before and prior[3]==key:
            previous_rows=battle.r3.ordinary.rows(before.state.vector)
            newly={j for j in dead if previous_rows[j][6] and previous_rows[j][1]>0}
            if len(newly)==1 and newly.issubset(prior[4]) and before.engine_steps+1==frame.engine_steps:
                j,=newly;proof=receipt(before,frame,env,prior[1],j,prior[2].get(getattr(pages,'_last_action',None)))
                if proof:
                    original_block=rows[j][3]
                    curl=before.state.vector[993+52*j+CURL] if original_block>0 else 0
                    if curl and not lethal_curl(before,frame,getattr(pages,'_last_action',None),j):
                        settled=None
                    else:
                        settled=(key,dead,{j:curl} if curl else {})
        if not settled or settled[:2]!=(key,dead) or out.action_gaps!=('death_boundary_unknown',):return out
        if (frame.action_gaps or frame.policy_mask!=frame.supported_actions or w['input']!=1 or w['queue']
                or w['end_queued'] or w['turn_ended'] or not battle.checked_bindings(frame,raw,env,set(dead),False)):return out
        state=list(out.state.vector)
        for j in dead:
            at=993+52*j
            if j in settled[2]:state[at+3]=0
            if before.state.vector[at+1]==0:
                state[at+10:at+52]=[0]*42
            elif j in settled[2]:state[at+CURL]=settled[2][j]
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(out,state=replace(out.state,vector=tuple(state)),supported_actions=frame.supported_actions,
                               policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish
    return owner
