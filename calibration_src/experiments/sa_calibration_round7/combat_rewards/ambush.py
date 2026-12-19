"""Publish the original Mushrooms ambush confirmation before exposing the first combat hand."""
from dataclasses import replace
from numbers import Integral
from threading import RLock
from uuid import uuid4
from experiments.reward_mask_parity193.session import OUTSIDE
from silent_env.observation import schema
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch

EVENT=schema()['enums']['Event']['HYPNOTIZING_COLORED_MUSHROOMS']+1
FUNGI=schema()['enums']['MonsterId']['FUNGI_BEAST']+1


def stage(v,w):
    if not (v[3]>0 and v[4:10]==(1,20,1,0,3,EVENT) and w[6:10]==(9,1,3,0)
            and w[:6]==v[:6] and w[16:24]==v[16:24] and w[32:112:2]==v[32:112:2] and w[706:898]==v[706:898]
            and [w[i] for i in range(993,1253,52) if w[i]]==[FUNGI]*3 and
            [v[i:i+6] for i in range(322,706,6) if v[i]]==[(8,0,0,0,0,1),(8,1,0,0,0,1)]):
        return None
    values=list(v)
    values[322:706]=[8,0,0,0,0,1]+[0]*378
    values[1769]=1
    values[2683:2748]=[2]+[0]*64
    values[2968:3114]=[2,1]+[0]*144
    return values


class Ambush:
    def __init__(self,owner):
        self.owner=owner
        self.current=self.battle=None
        self._lock=RLock()

    def __getattr__(self,k):
        return getattr(self.owner,k)

    def reset(self,*args,**kwargs):
        with self._lock:
            self.battle=None;self.current=self.owner.reset(*args,**kwargs)
            return self.current

    def reset_fixture(self,*args,**kwargs):
        with self._lock:
            self.battle=None;self.current=self.owner.reset_fixture(*args,**kwargs)
            return self.current

    def _show(self,v):
        actual=self.battle
        actions={110}
        for j in range(int(v[16])):
            if v[17+j] and actual.supported_actions[105+j]:
                actions.add(105+j)
        complete=all(not v[17+j] or (v[17+j] not in OUTSIDE and 105+j in actions) for j in range(int(v[16])))
        mask=tuple(i in actions for i in range(len(actual.supported_actions)))
        self.current=replace(actual,frame_id=str(uuid4()),state=replace(actual.state,vector=tuple(v)),page='MUSHROOMS_FIGHT_CONFIRM',
                             supported_actions=mask,policy_mask=mask if complete else None,
                             action_gaps=() if complete else ('remaining_event_potions',))
        return self.current

    def step(self,aid,*,frame_id,action_version):
        with self._lock:
            f=self.current
            if f is None or f.frame_id!=frame_id:
                raise StaleFrameError('Expired Mushrooms decision')
            if f.action_version!=action_version:
                raise InterfaceMismatch('Wrong action version')
            if self.battle is not None:
                if isinstance(aid,bool) or not isinstance(aid,Integral) or aid not in range(len(f.supported_actions)) or not f.supported_actions[aid]:
                    raise UnverifiedSemanticsError('Invalid Mushrooms confirmation action')
                if aid==110:
                    self.current=self.battle
                    self.battle=None
                    return self.current
                b=self.battle
                new=self.owner.step(aid,frame_id=b.frame_id,action_version=action_version)
                v,w=b.state.vector,new.state.vector
                index=17+aid-105
                if (new.engine_steps!=b.engine_steps+1 or w[index]!=0 or not v[index] or
                        w[:index]!=v[:index] or w[index+1:1761]!=v[index+1:1761]):
                    raise RuntimeError('Pre-fight discard changed battle state')
                self.battle=new
                values=list(f.state.vector);values[index]=0
                return self._show(values)
            actual=self.owner.step(aid,frame_id=frame_id,action_version=action_version)
            if aid==110 and f.page=='DELEGATED' and actual.page=='DELEGATED':
                values=stage(f.state.vector,actual.state.vector)
                if values is not None:
                    self.battle=actual
                    return self._show(values)
            self.current=actual
            return actual

    def real_action_mask(self,*,frame_id):
        if self.current is None or self.current.frame_id!=frame_id:
            raise StaleFrameError('Expired Mushrooms decision')
        return self.current.policy_mask
