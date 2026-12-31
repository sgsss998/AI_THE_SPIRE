"""Ordinary permanent death with the same physical and observed monster slots, on the existing game."""
from dataclasses import replace
from experiments.compact_transitions193 import TransitionSession
from experiments.natural_death_parity193.session import SettledSession as Previous
from experiments.death_frontier_review193.replay import observer
from experiments.public_hand_fees.session import SUFFIX
from experiments.runtime_death_boundary import session as old
from silent_env.interface import InterfaceMismatch
from silent_env.observation import schema

FEATURE='+ordinary-death-targets-v1'
PARTIAL='ordinary_death_other_actions_unverified'
MONSTERS=schema()['enums']['MonsterId']
VICTIMS={'RED_LOUSE','GREEN_LOUSE','SPIKE_SLIME_S','SPIKE_SLIME_M','ACID_SLIME_S','ACID_SLIME_M'}
COMPANIONS=VICTIMS|{'CULTIST','JAW_WORM','FUNGI_BEAST','LOOTER'}
CARDS=schema()['enums']['CardId']
STRIKE=CARDS['STRIKE_GREEN']+1
LETHAL_CARDS={CARDS[x]+1 for x in ('STRIKE_GREEN','SHIV','POISONED_STAB','BANE')}

def rows(v):
    return [v[i:i+52] for i in range(993,1253,52)]

def describe(b,v):
    ms=b['rows']; displayed=rows(v);count=len(ms)
    if (not b['in_battle'] or b['input']!=1 or not b['undecided'] or b['over'] or b['turn_ended'] or b['end_queued']
            or b['queue'] or b['card_queue'] or b['has_horn'] or b['has_specimen'] or not 2<=count<=5
            or b['physical_order']!=list(range(count)) or b['alive']!=count-1 or any(row[0] for row in displayed[count:])):return None
    dead=None
    for j,m in enumerate(ms):
        r=displayed[j]
        if (m['id'] not in COMPANIONS or m['half_dead'] or m['escaping'] or m['will_escape']
                or (MONSTERS[m['id']]+1,m['hp'],m['max'],m['block'])!=r[:4]):return None
        if m['hp']>0:
            if not m['targetable'] or r[4:7]!=(0,0,1):return None
            continue
        if (dead is not None or m['id'] not in VICTIMS or m['hp']!=0 or m['targetable'] or m['block']
                or r[4:10]!=(1,0,0,0,0,0) or set(m['powers'])-{'STRENGTH','WEAK'}
                or any(x for i,x in enumerate(r[10:],10) if i not in (21,23))
                or r[21]!=m['powers'].get('STRENGTH',0) or r[23]!=m['powers'].get('WEAK',0)):return None
        dead=j
    if dead is None:return None
    return dead, (v[3],v[4],tuple((m['id'],m['max']) for m in ms),dead)

def supported(frame,dead,count):
    bits=frame.supported_actions;v=frame.state.vector
    dead_targets=[*range(10+10*dead,20+10*dead),*range(75+5*dead,80+5*dead)]
    if any(bits[a] or (frame.policy_mask and frame.policy_mask[a]) for a in dead_targets):return None
    out=[False]*len(bits);out[170]=bits[170]
    for j in range(count):
        if j==dead:continue
        for i in range(10):
            a=(j+1)*10+i
            out[a]=bits[a] and v[1253+6*i]==STRIKE
    return tuple(out) if any(out) else None

class SettledSession(Previous):
    def _clear_memory(self):
        super()._clear_memory();self._ordinary_target=None

    def _publish(self,frame):
        previous=self._source;mark=self._ordinary_target
        result=super()._publish(frame)
        self._ordinary_target=None
        if self.phase==old.UNKNOWN and frame.page=='DELEGATED' and not frame.done and previous is not None:
            resolved=self._ordinary_frame(frame,previous,mark)
            if resolved is not None:
                vector,mask,mark=resolved
                self._ordinary_target=mark
                self.phase=old.CLEAR
                result=replace(result,state=replace(result.state,vector=vector),supported_actions=mask,policy_mask=None,
                               action_gaps=(*frame.action_gaps,PARTIAL))
        version=result.state.state_version.removesuffix(SUFFIX)+FEATURE+SUFFIX
        self._current=replace(result,state=replace(result.state,state_version=version))
        return self._current

    def _ordinary_frame(self,frame,previous,prior_mark):
        base=self._backing._current;src=self._backing._source;raw=src._current
        v=frame.state.vector;prev=previous.state.vector
        if (raw is None or raw is not self._backing._raw or self._parent._current is not frame
                or frame.state.vector!=base.state.vector or raw.engine_steps!=base.engine_steps or base.engine_steps!=frame.engine_steps
                or tuple(raw.raw_base[993:1253])!=v[993:1253] or not v[7] or frame.action_gaps or
                v[4]!=1 or v[5]!=20 or prev[3:8]!=v[3:8] or previous.done or previous.page!='DELEGATED'):return None
        b=observer().inspect(src._env)
        if b['steps']!=frame.engine_steps:return None
        desc=describe(b,v)
        if desc is None:return None
        j,mark=desc
        before,after=rows(prev),rows(v)
        if any(a[0]!=z[0] or a[2]!=z[2] for a,z in zip(before,after)):return None
        victim=before[j]
        if victim[1]>0:
            a=self._last_action
            if (not isinstance(a,int) or a//10!=j+1 or not previous.supported_actions[a]
                    or prev[1253+6*(a%10)] not in LETHAL_CARDS or any(x[1]!=y[1] for i,(x,y) in enumerate(zip(before,after)) if i!=j)
                    or victim[4:7]!=(0,0,1) or prev[902]!=v[902]
                    or any(x for i,x in enumerate(victim[10:],10) if i not in (21,23,27))):return None
        elif prior_mark!=mark:return None
        mask=supported(frame,j,len(b['rows']))
        if mask is None:return None
        public=list(v)
        for relative in (21,23):public[993+52*j+relative]=0
        return tuple(public),mask,mark

def attach(session):
    owner=session;seen=set()
    while not isinstance(owner,TransitionSession):
        if id(owner) in seen or not hasattr(owner,'delegate'):raise InterfaceMismatch('Missing death settlement owner')
        seen.add(id(owner));owner=owner.delegate
    if type(owner.pages) is not Previous or owner._frame is not None or owner.pages._current is not None:
        raise InterfaceMismatch('Expected a fresh spore-aware settlement owner')
    owner.pages=SettledSession(delegate=owner.pages._parent,backing=owner.backing)
    return session
