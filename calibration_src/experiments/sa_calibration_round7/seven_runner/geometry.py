"""Use the frozen candidate signature as the authority for model and state widths."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from functools import lru_cache
from experiments.episode_outcomes193.rollout import POLICY_VERSION
from ..double_split.session import TAG
@dataclass(frozen=True)
class Shape:
    actions:int
    width:int
    version:str
    seven:bool
    extra_at:int|None
scope=ContextVar('frozen_action_space',default=None)
@lru_cache(maxsize=32)
def signature(edition):return edition.interface_signature()
def describe(sig):
    version=sig.action_version
    if sig.actions==193 and version==POLICY_VERSION:return Shape(193,sig.observation_dimension,version,False,None)
    seven=TAG in version
    smoke=version.endswith('+hand-escape-clock-v1')
    expected_version=POLICY_VERSION+(TAG if seven else '')+('+hand-escape-clock-v1' if smoke else '')
    if (version!=expected_version or not (smoke or seven) or sig.actions!=(224 if smoke else 223)):
        raise ValueError('Unrecognized candidate action signature')
    return Shape(sig.actions,sig.observation_dimension,version,seven,sig.observation_dimension-(106 if seven else 0)-int(smoke) if seven else None)
@contextmanager
def using(sig):
    token=scope.set(describe(sig))
    try:yield
    finally:scope.reset(token)

def current():
    result=scope.get()
    if result is None:raise ValueError('Runner requires a frozen action signature')
    return result
