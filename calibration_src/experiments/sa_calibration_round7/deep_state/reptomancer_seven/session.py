"""Retain each observed dead dagger across repeated summons, projected through seven original targets."""
from dataclasses import replace
from ..reptomancer.session import inspect,family,REPTILE
from ...double_split.coordinates import decode,encode
from ...double_split.session import SevenPositions
from silent_env.interface import InterfaceMismatch

DAGGER=family.MONSTERS['DAGGER']+1

def groups(order):
    result={}
    for slot in order:
        if slot>=0:
            if result and slot<=last:return None
            last=slot
            result[slot]=0
        elif not result or last==2:return None
        else:result[last]+=1
    return result

def history(old,previous,current,raw,action):
    now=groups(current)
    if now is None:return None
    if old is None:
        return {} if current==[1,2,4] else None
    old_order,ghosts=old
    if old_order==current:return ghosts
    if (previous is None or action!=170 or previous.state.vector[3:8]!=raw.state.vector[3:8]
            or previous.engine_steps+1!=raw.engine_steps or previous.state.vector[902]+1!=raw.state.vector[902]):return None
    before=groups(old_order)
    if not before.keys()<=now.keys():return None
    output={}
    for slot,count in now.items():
        last_count=before.get(slot,0)
        if count not in (last_count,last_count+1):return None
        old_rows=ghosts.get(slot,())
        if len(old_rows)!=last_count:return None
        if count>last_count:
            if slot not in before:return None
            corpse=family.r3.ordinary.rows(previous.state.vector)[slot]
            if corpse[0]!=DAGGER or not corpse[2] or corpse[1] or corpse[3:7]!=(0,1,0,0):return None
            old_rows=((*corpse[:10],*([0]*42)),*old_rows)
        if count:output[slot]=old_rows
    return output

class Session(SevenPositions):
    def __init__(self,owner,engine,extra_start):
        self.extra_start=extra_start
        self.history=None
        super().__init__(owner,engine)

    def _capture(self,f):
        prior=self.pages._source;old=self.history
        self.history=None;self.verified_layout=False
        result=self.old_publish(f)
        if f.done or f.state.vector[4:9]!=(3,20,9,1,4) or f.state.vector[1097]!=REPTILE:return result
        w=inspect(self.engine,f,allow_seven=True)
        if w is None:return result
        order=w['physical_order'];ghosts=history(old,prior,order,f,getattr(self.pages,'_last_action',None))
        if ghosts is None:return result
        self.history=order,ghosts;self.verified_layout=True
        if f.page!='DELEGATED' or f.action_gaps or f.policy_mask!=f.supported_actions:return result
        raw=self.engine._raw;hand=w['input']==2 and raw.hand_order.active
        if not(hand or w['input']==1 and not w['queue']):return result
        dead={i for i,m in enumerate(w['rows']) if not m['targetable']}
        if not family.checked_bindings(f,raw,self.engine._source._env,dead,hand):return result
        gaps=('additional_hand_replacement_unverified',) if hand and raw.hand_order.selected else ()
        self.pages.phase=family.r3.phase.CLEAR
        self.pages._current=replace(result,supported_actions=f.supported_actions,policy_mask=None if gaps else f.policy_mask,action_gaps=gaps)
        return self.pages._current

    def _project(self,f):
        self.public=self.original=f
        self.reverse={a:a for a,on in enumerate(f.supported_actions) if on}
        v=list(f.state.vector)
        if f.done or v[4:9]!=[3,20,9,1,4] or v[1097]!=REPTILE:return f
        if not self.verified_layout:
            self.reverse={}
            self.public=replace(f,supported_actions=(False,)*len(f.supported_actions),policy_mask=None,
                                action_gaps=('reptomancer_retired_history_unverified',))
            return self.public
        order,ghosts=self.history;slots=groups(order);bodies=family.r3.ordinary.rows(v)
        complete=[];moves=[]
        for slot,count in slots.items():
            complete.append(bodies[slot]);moves.append(v[3168+slot]);complete.extend(ghosts.get(slot,()));moves.extend([0]*count)
        v[1770]=len(complete)
        complete.extend([(0,)*52]*(7-len(complete)));moves.extend([0]*(7-len(moves)))
        v[993:1253]=[n for row in complete[:5] for n in row];v[3168:3173]=moves[:5]
        start=self.extra_start
        if len(v)<start+106 or any(v[start:start+106]):raise InterfaceMismatch('Missing unoccupied seven-monster extension')
        v[start:start+106]=[n for row in complete[5:] for n in row]+moves[5:]
        reverse={}
        for native in self.reverse:
            addr=decode(native)
            if addr is None:action=native
            else:
                if addr.target not in order:raise InterfaceMismatch('Reserved snake slot is exposed')
                action=encode(addr.kind,addr.item,order.index(addr.target))
            if action in reverse or action>=len(f.supported_actions):raise InterfaceMismatch('Duplicate snake physical target')
            reverse[action]=native
        self.reverse=reverse;mask=tuple(a in reverse for a in range(len(f.supported_actions)))
        self.public=replace(f,state=replace(f.state,vector=tuple(v)),supported_actions=mask,policy_mask=None if f.policy_mask is None else mask)
        return self.public

    def from_storage(self,policy_id):
        aid=getattr(self.delegate,'from_storage',lambda a:a)(policy_id)
        return next((public for public,native in self.reverse.items() if native==aid),None)

def attach(owner,engine,extra_start):
    return Session(owner,engine,extra_start)
