"""Reopen the actual legal combat actions after a proven HP-loss or Horn-grant sequence."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_enemy_exits import session as previous
from ..death_causes import blast
from ..following_combat.session import decision_pages,CARDS
from ..gremlin_thieves.probe import FIELD
from ...ordinary_pairs import horn,horn_shuffle
from ...combat_edges.last_stops.choices.session import probe
battle=previous.battle
CHOKED=battle.STATUS['CHOKED']
ROWS=battle.r3.ordinary.rows
STRIKE=CARDS['STRIKE_GREEN']+1
DEFEND=CARDS['DEFEND_GREEN']+1
SHIV=CARDS['SHIV']+1
PREDATOR=CARDS['PREDATOR']+1
NEUTRAL=CARDS['NEUTRALIZE']+1
@lru_cache
def editor():
    with TemporaryDirectory() as d:return previous.build(d,Path(__file__).with_name('counter.cpp'),'_registered_choke_control')

def dead_slots(rows):
    return tuple(i for i,r in enumerate(rows) if r[0] and not r[1] and not r[6] and r[4] and not r[5])

def choke(previous_env,now,move,target,stacks):
    trial=previous_env.clone()
    editor().without_choke(previous_env,trial,target,stacks)
    if not trial.is_valid(move) or not trial.step(move) or trial.done:return False
    past=ROWS(tuple(previous_env.observe()));alternative=ROWS(tuple(trial.observe()));real=ROWS(tuple(now.observe()))
    o,c,r=past[target],alternative[target],real[target]
    # The card by itself must leave the owner alive. Choke's HP_LOSS bypasses existing block.
    if not (o[0]==c[0]==r[0] and o[2]==c[2]==r[2] and 0<c[1]<=stacks and c[6] and not r[1] and not r[6]
            and c[3]==r[3] and 0<=r[3]<=o[3] and not c[CHOKED] and r[CHOKED]==stacks):return False
    if any(other!=real[j] for j,other in enumerate(alternative) if j!=target):return False
    return (blast.counter().same_streams(now,trial) and probe().cards(now,now.steps)==probe().cards(trial,trial.steps)
            and tuple(trial.observe())[:993]==tuple(now.observe())[:993])

def install_physics(engine):
    src=engine._source
    if getattr(src,'_registered_choke_physics',False):return engine
    prior_step=src.step;prior_capture=src._capture;pending=None
    def step(a,*,frame_id):
        nonlocal pending
        with src._lock:
            raw=src._current
            if raw is not None and raw.frame_id==frame_id and type(a) is int and 0<=a<60:
                v=raw.raw_base
                if v[5:8]==(20,9,1) and v[1253+(a%10)*6] in (STRIKE,DEFEND,SHIV) and horn.HORN not in v[32:112:2]:
                    targets=[j for j,r in enumerate(ROWS(v)) if r[0] in previous.LOUSE and r[6] and r[3]>0 and
                             0<r[1]<=r[CHOKED] and sum(bool(x) for x in r[10:])==1]
                    b=next((b for b in raw.bindings if b.policy_id==a and b.operation=='fixed'),None) if len(targets)==1 else None
                    if b and raw.backend_mask[b.simulator_id]:
                        j=targets[0];old=ROWS(v)[j];trial=src._env.clone()
                        if trial.is_valid(b.simulator_id) and trial.step(b.simulator_id) and not trial.done and choke(src._env,trial,b.simulator_id,j,int(old[CHOKED])):
                            r=ROWS(tuple(trial.observe()))[j]
                            values=(j,int(r[0]),int(r[2]),int(old[CHOKED]),int(r[3]))
                            if editor().settle_choke(trial,*values):pending=(raw.engine_steps+1,'choke',values)
                if v[5:8]==(20,9,1) and a>=10 and v[1253+(a%10)*6] in (PREDATOR,NEUTRAL) and horn.HORN in v[32:112:2]:
                    t=(a-10)//10;rows=ROWS(v);r=rows[t]
                    if r[0] in previous.LOUSE and r[6] and any(r[battle.STATUS[k]] for k in ('POISON','STRENGTH')):
                        binding=next((b for b in raw.bindings if b.policy_id==a and b.operation=='fixed'),None)
                        if binding and raw.backend_mask[binding.simulator_id]:
                            trial=src._env.clone()
                            if trial.is_valid(binding.simulator_id) and trial.step(binding.simulator_id) and not trial.done:
                                post=tuple(trial.observe());out=ROWS(post)[t]
                                piles=tuple(tuple(tuple(card) for card in pile) if i<4 else tuple(pile) for i,pile in enumerate(probe().cards(trial,trial.steps)))
                                if (not any(out[off] for k,off in battle.STATUS.items() if k not in ('POISON','STRENGTH')) and
                                        horn_gain(v,post,a%10,t,horn.cards(engine),piles,horn_shuffle.stream(src._env),horn_shuffle.stream(trial))):
                                    values=(t,int(out[0]),int(out[2]),int(out[battle.STATUS['POISON']]),int(out[battle.STATUS['STRENGTH']]))
                                    if editor().settle_horn(trial,*values):pending=(raw.engine_steps+1,'horn',values)
            try:return prior_step(a,frame_id=frame_id)
            finally:pending=None
    def capture():
        nonlocal pending
        if pending and src._env.steps==pending[0]:
            tick,rule,values=pending;pending=None
            apply=editor().settle_choke if rule=='choke' else editor().settle_horn
            if not apply(src._env,*values):raise RuntimeError('Physical death differs from its independent clone')
            if rule=='choke':src._last_registered_choke=(tick,values[0])
        return prior_capture()
    src.step=step;src._capture=capture;src._registered_choke_physics=True
    return engine

def horn_gain(old,new,cardpos,target,pre,post,rng1,rng2):
    hand,discard,draw=pre[:3];current,used,remaining=post[:3]
    if cardpos>=len(hand):return False
    card=hand[cardpos];cid,_,rank,_,cost,free,*_=card
    if cid not in (PREDATOR,NEUTRAL) or free or cost<0 or new[901]!=old[901]-cost+1 or old[:3]!=new[:3]:return False
    if old[FIELD['status_draw_card_next_turn']]+(2 if cid==PREDATOR else 0)!=new[FIELD['status_draw_card_next_turn']]:return False
    a,b=ROWS(old),ROWS(new)
    if any(r!=b[i] for i,r in enumerate(a) if i!=target):return False
    victim,out=a[target],b[target]
    if not victim[6] or victim[1]<=0 or victim[0] not in previous.LOUSE or out[6] or out[1] or victim[:1]+victim[2:3]!=out[:1]+out[2:3]:return False
    removed=hand[:cardpos]+hand[cardpos+1:]
    if draw:
        return current==removed+draw[-1:] and remaining==draw[:-1] and used==discard+(card,) and rng1==rng2
    if not discard or rng1 is None or rng2 is None:return False
    ordered,ending=horn_shuffle.deck(discard+(card,),rng1)
    return current==removed+ordered[-1:] and remaining==ordered[:-1] and not used and rng2==ending

def install(owner):
    pages=decision_pages(owner);back=pages._backing;orig=pages._publish
    if pages._source is not None or getattr(pages,'_choke_and_horn_card',False):raise ValueError('Install on a fresh room')
    source=None;verified=None
    def publish(f):
        nonlocal source,verified
        before=pages._source;past=source;source=None
        result=orig(f);v=f.state.vector;raw=back._raw;env=back._source._env
        if f.done or f.page!='DELEGATED' or v[5:8]!=(20,9,1) or raw is not back._source._current or raw.engine_steps!=f.engine_steps:
            verified=None;return result
        rows=ROWS(v);roster=tuple((int(r[0]),int(r[2])) for r in rows if r[0])
        if not 2<=len(roster)<=5 or any(m not in previous.LOUSE for m,_ in roster):
            verified=None;return result
        key=(tuple(v[3:8]),roster)
        if verified and verified[0]!=key:verified=None
        dead=dead_slots(rows);gained=horn.HORN in v[32:112:2];choked=[j for j,r in enumerate(rows) if r[6] and r[3]>0 and 0<r[1]<=r[CHOKED]]
        full=not result.action_gaps and result.policy_mask==result.supported_actions
        if (choked or gained) and (full or verified):
            source=(f,key,None,horn.cards(back),horn_shuffle.stream(env) if gained else None,
                    {b.policy_id:b.simulator_id for b in raw.bindings},tuple(choked),gained)
        if not dead or len(dead)>=len(roster):verified=None;return result
        if past and past[0] is before and past[1]==key and before.engine_steps+1==f.engine_steps:
            a=getattr(pages,'_last_action',None);pv=before.state.vector;new=set(dead)-set(dead_slots(ROWS(pv)))
            if len(new)==1 and type(a) is int and a in past[5] and 0<=a<60 and before.supported_actions[a] and v[902]==pv[902]:
                t,=new;c=pv[1253+(a%10)*6];ok=False
                if t in past[6] and c in (STRIKE,DEFEND,SHIV) and not past[7]:
                    ok=getattr(back._source,'_last_registered_choke',None)==(f.engine_steps,t)
                if past[7] and a>=10 and t==(a-10)//10:
                    ok=horn_gain(pv,v,a%10,t,past[3],horn.cards(back),past[4],horn_shuffle.stream(env))
                if ok:verified=(key,dead)
        if (verified!=(key,dead) or result.action_gaps!=('death_boundary_unknown',) or f.action_gaps or
                f.policy_mask!=f.supported_actions or raw.raw_base[993:1253]!=v[993:1253]):return result
        witness=battle.r3.ordinary.observer().inspect(env)
        if (not witness['undecided'] or witness['over'] or witness['physical_order']!=list(range(len(roster))) or
                witness['input']!=1 or any(witness[k] for k in ('queue','card_queue','turn_ended','end_queued')) or
                witness['alive']!=len(roster)-len(dead) or any(m[k] for m in witness['rows'] for k in ('escaping','half_dead','will_escape')) or
                not battle.checked_bindings(f,raw,env,set(dead),False)):return result
        vector=list(result.state.vector)
        for j in dead:
            at=993+52*j
            vector[at+10:at+52]=[0]*42
        pages.phase=battle.r3.phase.CLEAR
        pages._current=replace(result,state=replace(result.state,vector=tuple(vector)),supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=())
        return pages._current
    pages._publish=publish;pages._choke_and_horn_card=True
    return owner
