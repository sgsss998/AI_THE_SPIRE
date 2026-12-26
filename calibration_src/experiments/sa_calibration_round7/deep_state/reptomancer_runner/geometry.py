from contextlib import contextmanager
from dataclasses import replace
from ...seven_runner import geometry as base
from ..reptomancer_seven.edition import TAG

signature=base.signature
current=base.current

def describe(sig):
    if not sig.action_version.endswith(TAG):return base.describe(sig)
    previous=replace(sig,action_version=sig.action_version.removesuffix(TAG))
    shape=base.describe(previous)
    if not shape.seven or shape.actions!=224 or TAG not in sig.state_version or not sig.action_coordinates.endswith(TAG):
        raise ValueError('Inconsistent signed Reptomancer state, geometry or action set')
    if sig.observation_dimension<3280:raise ValueError('Missing original target rows')
    return replace(shape,version=sig.action_version)

@contextmanager
def using(sig):
    token=base.scope.set(describe(sig))
    try:yield
    finally:base.scope.reset(token)
