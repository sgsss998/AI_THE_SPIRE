"""Let the original introduction, escalating prices and exit occupy distinct public decisions."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from uuid import uuid4

from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from ..death_family.thief_rewards.observation.build import build
from ..grids.session import EVENT

SKULL=EVENT["KNOWING_SKULL"]
HERE=Path(__file__).resolve().parent

@lru_cache(maxsize=1)
def reader():
    with TemporaryDirectory() as folder:
        return build(folder,HERE/"prices.cpp","_r7_skull_prices")


def is_skull(frame):
    return not frame.done and frame.state.vector[5:10]==(20,1,0,3,SKULL)


class Session:
    def __init__(self,delegate,engine):
        self.delegate=delegate
        self.engine=engine
        self._lock=RLock()
        self.stage=None
        self.base=self.public=None

    def __getattr__(self,name):
        return getattr(self.delegate,name)

    def publish(self,frame):
        self.base=frame
        if self.stage is None:
            self.public=frame
            return frame
        v=list(frame.state.vector)
        v[6:10]=[1,0,3,SKULL]
        v[2968:3114]=[2,int(self.stage=="leave")]+[0]*144
        if self.stage=="ask":
            prices=reader().read(self.engine._source._env,frame.engine_steps)
            for slot,cost in enumerate(prices):
                start=2970+slot*9
                if not frame.supported_actions[110+slot] or cost<6:
                    raise InterfaceMismatch("Unbound Knowing Skull offer")
                v[start]=1
                v[start+1]=cost
                if slot==1:
                    v[start]=5
                    v[start+3]=90
                if slot==2:
                    v[start]=129
                    v[start+8]=1
            mask=frame.supported_actions
        else:
            v[322:706]=[8,0,0,0,0,1]+[0]*378
            v[1769]=1
            v[2683:2748]=[2]+[0]*64
            mask=tuple(i==110 or (70<=i<110 and b) for i,b in enumerate(frame.supported_actions))
        self.public=replace(frame,frame_id=str(uuid4()),state=replace(frame.state,vector=tuple(v)),
            page="KNOWING_SKULL_"+self.stage.upper(),supported_actions=mask,
            policy_mask=mask if frame.policy_mask is not None else None)
        return self.public

    def new(self,reset,*args,**kwargs):
        self.stage=None
        frame=reset(*args,**kwargs)
        if is_skull(frame):
            self.stage="intro"
        return self.publish(frame)

    def reset(self,*args,**kwargs):
        with self._lock:
            return self.new(self.delegate.reset,*args,**kwargs)

    def reset_fixture(self,*args,**kwargs):
        with self._lock:
            return self.new(self.delegate.reset_fixture,*args,**kwargs)

    def real_action_mask(self,*,frame_id):
        with self._lock:
            if self.public is None or self.public.frame_id!=frame_id:
                raise StaleFrameError("Expired Knowing Skull decision")
            return self.public.policy_mask

    def step(self,action,*,frame_id,action_version):
        with self._lock:
            frame=self.public
            if frame is None or frame.frame_id!=frame_id:
                raise StaleFrameError("Expired decision")
            if action_version!=frame.action_version:
                raise InterfaceMismatch("Action version changed")
            if isinstance(action,bool) or not isinstance(action,Integral) or not (0<=action<len(frame.supported_actions)) or not frame.supported_actions[action]:
                raise UnverifiedSemanticsError("Unavailable event input")
            if self.stage in ("intro","leave") and action==110:
                self.stage="ask" if self.stage=="intro" else None
                return self.publish(self.base)
            after=self.delegate.step(action,frame_id=self.base.frame_id,action_version=action_version)
            if after.done:
                self.stage=None
            elif self.stage=="ask" and action==113 and after.state.vector[6]==5:
                self.stage="leave"
            elif self.stage is None and is_skull(after):
                self.stage="intro"
            elif self.stage=="ask" and not is_skull(after):
                self.stage=None
            return self.publish(after)
