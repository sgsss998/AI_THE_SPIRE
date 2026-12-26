"""Register both frozen legacy geometries and the optional exact Courier state suffix."""
from contextlib import contextmanager
from dataclasses import replace
from ....deep_state.reptomancer_runner import geometry as legacy
from .candidate import TAG,MINIMAL
signature=legacy.signature
current=legacy.current

def tail(version):
    if version.endswith(TAG):return 9
    if version.endswith(MINIMAL):return 0
    return None

def describe(sig):
    size=tail(sig.action_version)
    if size is None:return legacy.describe(sig)
    tag=TAG if size else MINIMAL
    if not sig.state_version.endswith(tag) or sig.observation_dimension<=size:raise ValueError('Courier state and action registration disagree')
    parent=replace(sig,action_version=sig.action_version.removesuffix(tag),state_version=sig.state_version.removesuffix(tag),
                   observation_dimension=sig.observation_dimension-size,action_coordinates=sig.action_coordinates.removesuffix(tag))
    shape=legacy.describe(parent)
    return replace(shape,version=sig.action_version,width=sig.observation_dimension)

def smoke_offset(shape):
    if shape.actions!=224:raise ValueError('Signature has no smoke wait')
    return shape.width-1-(tail(shape.version) or 0)

@contextmanager
def using(sig):
    token=legacy.base.scope.set(describe(sig))
    try:yield
    finally:legacy.base.scope.reset(token)
