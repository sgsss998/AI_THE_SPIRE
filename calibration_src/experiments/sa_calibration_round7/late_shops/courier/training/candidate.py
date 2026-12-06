"""Compose the Courier seller and an optional nine-coordinate process state with a signed parent."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from threading import RLock
from types import SimpleNamespace
from silent_env.runtime import StaleFrameError,InterfaceMismatch
from . import process,session
TAG='+r7-courier-character-and-process-v1'
MINIMAL='+r7-courier-character-sales-v1'
HERE=Path(__file__).parent

class Public:
    def __init__(self,delegate,engine,tracker,with_state):
        self.delegate=delegate;self.engine=engine;self.tracker=tracker;self.with_state=with_state
        self.lock=RLock();self.original=None;self.current=None
    def __getattr__(self,k):return getattr(self.delegate,k)
    def project(self,f):
        self.original=f;tag=TAG if self.with_state else MINIMAL
        suffix=()
        if self.with_state:
            if self.tracker.native is not None and f.page!='SHOP_SCREEN':self.tracker.aligned=None
            suffix=process.vector(*self.tracker.state(self.engine._source._env))
        self.current=replace(f,state=replace(f.state,vector=f.state.vector+suffix,state_version=f.state.state_version+tag),action_version=f.action_version+tag)
        return self.current
    def reset(self,*args,**kw):
        with self.lock:
            f=self.delegate.reset(*args,**kw)
            self.tracker.reset(self.engine._source._env)
            return self.project(f)
    def reset_fixture(self,*args,**kw):
        with self.lock:
            f=self.delegate.reset_fixture(*args,**kw)
            self.tracker.reset(self.engine._source._env,fixture=True)
            return self.project(f)
    def step(self,action_id,*,frame_id,action_version,**kwargs):
        with self.lock:
            f=self.current
            if f is None or frame_id!=f.frame_id:raise StaleFrameError('Expired Courier frame')
            if action_version!=f.action_version:raise InterfaceMismatch('Different Courier version')
            return self.project(self.delegate.step(action_id,frame_id=frame_id,action_version=self.original.action_version,**kwargs))
    def real_action_mask(self,*,frame_id):
        if self.current is None or self.current.frame_id!=frame_id:raise StaleFrameError('Expired Courier frame')
        return self.current.policy_mask
    def process_record(self):
        from copy import deepcopy
        return deepcopy(self.tracker.record)

def wrap(parent,checks=None,*,with_state=True):
    tag=TAG if with_state else MINIMAL
    def make_engine(*,process_master=process.DEFAULT_MASTER,process_words=None,purchase_sound=True,original_sources=None,**kwargs):
        engine=parent.make_engine(**kwargs)
        if hasattr(engine,'_courier_reward_process'):raise ValueError('Duplicate Courier seller')
        tracker=process.Process(process_master,initial_words=process_words,native_sources=original_sources,sound=purchase_sound)
        engine._courier_reward_process=tracker
        return session.install(engine,tracker)
    def make_session(engine=None):
        e=make_engine() if engine is None else engine
        if not hasattr(e,'_courier_reward_process'):raise ValueError('Create the candidate engine with make_engine')
        return Public(parent.make_session(e),e,e._courier_reward_process,with_state)
    @lru_cache(maxsize=1)
    def signature():
        p=parent.interface_signature()
        inputs=(HERE/'session.py',HERE/'process.cpp',HERE/'process.py',HERE/'candidate.py',HERE/'audit.py',HERE.parent/'colored/align.cpp',
                HERE.parent/'colored/replay.py',HERE.parent/'colored/survey.py',HERE.parent/'prediction/predict.py',HERE.parent/'prediction/RESULT.json',HERE.parent/'supplies/session.py',HERE.parent/'natural/independent.py')
        changes=''.join(sha256(file.read_bytes()).hexdigest() for file in inputs)
        def digest(old):return sha256((tag+changes+old).encode()).hexdigest()
        return replace(p,observation_dimension=p.observation_dimension+(9 if with_state else 0),state_version=p.state_version+tag,
             state_sha256=digest(p.state_sha256),state_decoder_sha256=digest(p.state_decoder_sha256),action_version=p.action_version+tag,
             action_adapter_version=p.action_adapter_version+tag,action_coordinates=p.action_coordinates+tag,action_contract_sha256=digest(p.action_contract_sha256),
             action_source_sha256=digest(p.action_source_sha256))
    from .audit import extend
    return SimpleNamespace(__name__=parent.__name__+'.courier_process',__file__=__file__,make_engine=make_engine,make_session=make_session,interface_signature=signature,
            courier_parent_signature=parent.interface_signature,courier_extra=9 if with_state else 0,checks=extend(checks or getattr(parent,'checks',None),parent.interface_signature,tag,with_state))
