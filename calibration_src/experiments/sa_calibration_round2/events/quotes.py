"""Publish decision-bearing A20 event numbers on the same live frame as the action buttons."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from experiments.policy_event_integration.session import load_extension
from experiments.public_hand_fees.session import SUFFIX
from silent_env.observation import schema
from silent_env.interface import InterfaceMismatch

HERE=Path(__file__).resolve().parent
BUILD=HERE/'build/BUILD.json'
PIN='df46d1f2de089b18c45f98543a8f541a842e0ff861e393dc3b6f60ae7fd98149'
TAG='+r2-event-quotes-v1'
EVENTS=schema()['enums']['Event']
SCRAP=EVENTS['SCRAP_OOZE']+1
SNAKE=EVENTS['THE_SSSSSERPENT']+1
ROWS=(8,0,0,0,0,1,8,1,0,0,0,1)


@lru_cache(maxsize=1)
def observer():
    return load_extension(BUILD,PIN)


def offer(frame,engine):
    v=frame.state.vector
    if frame.done or frame.page!='DELEGATED' or v[4:9]!=(1,20,1,0,3) or v[9] not in (SCRAP,SNAKE):
        return v
    if v[322:334]!=ROWS or any(v[334:706]) or not all(frame.supported_actions[110:112]):
        return v
    if v[1769] not in (2,16) or any(v[2968:3114]):
        raise InterfaceMismatch('The previous event representation differs from the reviewed layout')
    hp,chance,gold=observer().read_offer(engine._source._env,frame.engine_steps,int(v[9]))
    if v[9]==SCRAP:
        # After eight failures the displayed 105 exceeds the signed percent range.
        # The HP cost still has its own independent known bit.
        row=(65,hp,0,0,0,0,0,chance,0) if chance<=100 else (1,hp,0,0,0,0,0,0,0)
    else:
        row=(4,0,0,gold,0,0,0,0,0)
    return v[:1769]+(2,)+v[1770:2968]+(2,0)+row+v[2979:]


class QuoteSession:
    def __init__(self,engine,delegate):
        self.engine=engine
        self.delegate=delegate
        self._lock=delegate._lock
        self._frame=None

    def __getattr__(self,name):
        return getattr(self.delegate,name)

    def _publish(self,frame):
        v=offer(frame,self.engine)
        version=frame.state.state_version
        if not version.endswith(SUFFIX):
            raise InterfaceMismatch('R2 expects the signed public hand-cost parent')
        state=replace(frame.state,state_version=version.removesuffix(SUFFIX)+TAG+SUFFIX,vector=v)
        self._frame=replace(frame,state=state)
        return self._frame

    def reset(self,*args,**kwargs):
        with self._lock:
            return self._publish(self.delegate.reset(*args,**kwargs))

    def reset_fixture(self,request):
        with self._lock:
            return self._publish(self.delegate.reset_fixture(request))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            return self._publish(self.delegate.step(action_id,frame_id=frame_id,action_version=action_version))
