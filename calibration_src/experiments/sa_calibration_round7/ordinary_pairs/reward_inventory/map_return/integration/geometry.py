from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
from .....late_shops.courier.training import geometry as base
from .....seven_runner.geometry import scope,current
from ... import candidate as narrow
from .. import candidate as maps
from . import edition,compose

signature=base.signature
active=ContextVar('cauldron_parent_and_candidate',default=None)

@contextmanager
def for_runtime(module):
    parent=getattr(module,'map_return_parent',None)
    if parent is None:
        if module.interface_signature()!=edition.interface_signature():raise ValueError('Declare map_return_parent on this runtime')
        parent=edition.parent
    sig=module.interface_signature()
    if sig!=compose.wrap(parent).interface_signature():raise ValueError('The 3445-field runtime does not match its declared parent')
    key=active.set((parent.interface_signature(),sig))
    try:yield
    finally:active.reset(key)

def registered():
    return active.get() or (edition.parent.interface_signature(),edition.interface_signature())

def describe(sig):
    old,registered_candidate=registered()
    if (sig!=registered_candidate or sig.action_version!=old.action_version+maps.TAG or sig.state_version!=old.state_version+narrow.TAG+maps.TAG
            or sig.actions!=old.actions or sig.observation_dimension!=old.observation_dimension+6):
        raise ValueError('Unregistered Cauldron geometry or displaced process state')
    shape=base.describe(old)
    if base.tail(old.action_version)!=9 or shape.actions!=224:
        raise ValueError('Expected a signed parent with a smoke clock and nine process values')
    return replace(shape,width=sig.observation_dimension,version=sig.action_version)

def tail(version):
    if not version.endswith(maps.TAG):return base.tail(version)
    parent_size=base.tail(version.removesuffix(maps.TAG))
    if parent_size!=9:raise ValueError('Missing physical process slice')
    return parent_size+6

def smoke_offset(shape):
    if shape.actions!=224:raise ValueError('No registered escape clock')
    return shape.width-1-tail(shape.version)

@contextmanager
def using(sig):
    token=scope.set(describe(sig))
    try:yield
    finally:scope.reset(token)
