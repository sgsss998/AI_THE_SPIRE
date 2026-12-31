"""Resolve a named and signed 3657-field observation through its registered physical parent."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
from ..registered_exploder_timer import candidate as timer
from ..natural_act_four.darkling_intent import candidate as darkling
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import geometry as parent_layout
from ...seven_runner.geometry import scope, current, signature

registered=ContextVar('registered_exploder_runtime',default=None)
def parent_of(module):
    parent=getattr(module,'calibrated',None)
    if parent is None:raise ValueError('Missing signed 3652-field parent')
    expected=timer.wrap(darkling.wrap(parent)).interface_signature()
    if module.interface_signature()!=expected:raise ValueError('Unregistered Exploder timer interface or parent hash')
    return parent

@contextmanager
def for_runtime(module):
    parent=parent_of(module)
    with parent_layout.for_runtime(parent):
        token=registered.set((parent,module.interface_signature()))
        try:yield
        finally:registered.reset(token)

def describe(sig):
    pair=registered.get()
    if pair is None or sig!=pair[1] or (sig.observation_dimension,sig.actions)!=(3657,224):
        raise ValueError('Expected the registered 3657/224 model')
    shape=parent_layout.describe(pair[0].interface_signature())
    if shape.width!=3652 or shape.extra_at!=3323:raise ValueError('Unexpected parent target positions')
    return replace(shape,width=3657)

def tail(version):
    if registered.get() is None:raise ValueError('Missing physical parent')
    return parent_layout.tail(version)+5

def smoke_offset(shape):
    if (shape.width,shape.actions,shape.extra_at)!=(3657,224,3323):raise ValueError('Unexpected timer runtime geometry')
    return 3429

@contextmanager
def using(sig):
    token=scope.set(describe(sig))
    try:yield
    finally:scope.reset(token)
