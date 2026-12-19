"""Verify every usable reward and belt action when an ordinary Singing Bowl owner holds a combat-only bottle."""
from dataclasses import replace

from experiments.reward_ui_adapter.adapter import Unsupported
from ..following_bowl.session import OrdinaryBowl
from ...event_results.session import deck, relics, relic_id
from ...shop_range.audit import POT
from ...special_loot.session import card_groups

BELT = {k for k, name in POT.items() if name in ('GAMBLERS_BREW', 'WEAK_POTION')}
RELICS = {relic_id('RING_OF_THE_SNAKE'), relic_id('SINGING_BOWL')}


def check(frame, owner):
    if (type(owner) is not OrdinaryBowl or not owner.active or frame.page not in ('COMBAT_REWARD','CARD_REWARD')
            or frame.action_gaps != ('native_reward_legal_oracle_partial',) or owner.frame().policy.unknown_actions):
        return False
    packet = owner.p
    if owner.provider.peek()!=packet or packet.step_count!=frame.engine_steps or owner.core._current.engine_steps!=frame.engine_steps:
        return False
    v = frame.state.vector
    raw = packet.base
    belt = raw[17:17+int(raw[16])]
    if (raw[:6]!=v[:6] or raw[16:112]!=v[16:112] or deck(raw)!=deck(v)
            or set(dict(relics(raw)))!=RELICS or len(belt)!=2 or len([w for w in belt if w])!=1
            or any(w and w not in BELT for w in belt)):
        return False
    rows=owner._read()
    if rows!=owner.rows or any(r[0] not in (1,4,6,14) or not r[5] for r in rows):
        return False
    groups=card_groups(rows)
    if groups not in ([],[0]) or any(r[3] for r in rows):
        return False
    if (sum(r[0]==1 for r in rows)!=3*len(groups) or sum(r[0]==14 for r in rows)!=len(groups)
            or sum(r[0]==6 for r in rows)!=1 or not owner.memory.issubset(groups)):
        return False
    slot=next(i for i,w in enumerate(belt) if w)
    physical = {i for i,x in enumerate(packet.mask146) if x}
    if physical!={75+slot, *range(81,81+len(rows))}: return False
    bindings={(b.policy_id,b.simulator_id) for b in owner.core._current.action_bindings}
    if (105+slot,75+slot) not in bindings or any((70+j,50+5*j) in bindings for j in range(len(belt))):
        return False
    screen=[]
    choices={105+slot:('discard',slot)}
    if owner.bundle is None:
        if frame.page!='COMBAT_REWARD':return False
        for i,row in enumerate(rows):
            if row[0]==4:
                choices[110+len(screen)]=('gold',i);screen.append((*row[:5],1))
        for group in groups:
            choices[110+len(screen)]=('open',group);screen.append((15,0,0,group,0,1))
        screen.extend((*r[:4],1,0) for r in rows if r[0]==1 and r[3] in owner.memory)
        choices[171]=('proceed',next(i for i,r in enumerate(rows) if r[0]==6))
    else:
        if frame.page!='CARD_REWARD' or owner.bundle not in groups:return False
        for typ,kind in ((1,'card'),(14,'bowl')):
            for i,row in enumerate(rows):
                if row[0]==typ and row[3]==owner.bundle:
                    choices[110+len(screen)]=(kind,i);screen.append((*row[:5],1))
        choices[177]=('back',None)
    shown=[v[k:k+6] for k in range(322,706,6)]
    if (shown[:len(screen)]!=screen or any(any(r) for r in shown[len(screen):])
            or choices!=owner.choices or set(choices)!={i for i,x in enumerate(frame.supported_actions) if x}):
        return False
    wire={a:(op,None if op in ('back','open') else 75+j if op=='discard' else 81+j) for a,(op,j) in choices.items()}
    if wire!=owner._actions:return False
    env=owner.provider.backend._env
    if any(not env.is_valid(i) for i in physical):return False
    for a,(op,idx) in choices.items():
        code=wire[a][1]
        if code is None:continue
        trial=env.clone()
        if not trial.step(code):return False
        w=tuple(trial.observe())
        stats=list(raw[:3]); cards=deck(raw); expected_belt=list(belt);rest=list(rows)
        if op=='discard':expected_belt[idx]=0
        elif op=='gold':stats[2]+=rows[idx][1];rest.pop(idx)
        elif op in ('card','bowl'):
            if op=='card':cards+=((int(rows[idx][1]),int(rows[idx][2])),)
            else:stats[0]+=2;stats[1]+=2
            rest=[r for r in rest if r[0] not in (1,14)]
        if (tuple(stats)!=w[:3] or w[3:6]!=raw[3:6] or w[12:15]!=raw[12:15] or relics(w)!=relics(raw)
                or list(w[17:17+int(w[16])])!=expected_belt or deck(w)!=cards):
            return False
        if op=='proceed':
            if w[6]!=5:return False
        elif (w[6]!=2 or [w[k:k+6] for k in range(322,706,6) if w[k]]!=rest):return False
    return True


def project(frame,engine):
    try:
        verified = check(frame,engine._inner.delegate._reward)
    except Unsupported:
        return frame
    if verified:
        return replace(frame,policy_mask=frame.supported_actions,action_gaps=())
    return frame
