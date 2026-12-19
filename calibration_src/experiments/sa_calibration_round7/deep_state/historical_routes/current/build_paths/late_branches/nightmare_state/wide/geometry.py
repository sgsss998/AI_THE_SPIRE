"""Register the card-instance suffix while preserving every physical action coordinate."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
from ....panache.wide import geometry as old
from .. import edition,full

registered=ContextVar('r7_card_instances_registered',default=None)
@contextmanager
def for_runtime(module):
    parent=getattr(module,'card_parent',None)
    if parent is None or module.interface_signature()!=edition.wrap(parent,parent.interface_signature()).interface_signature():
        raise ValueError('Unregistered 3652-field model or parent source')
    with old.for_runtime(parent):
        token=registered.set((parent,module.interface_signature()))
        try:yield
        finally:registered.reset(token)
def describe(sig):
    parent,expected=registered.get() or (full.card_parent,full.interface_signature())
    if sig!=expected or (sig.observation_dimension,sig.actions)!=(3652,224):
        raise ValueError('Expected the signed 3652/224 model')
    with old.for_runtime(parent):shape=old.describe(parent.interface_signature())
    if (shape.width,shape.actions,shape.seven,shape.extra_at)!=(3446,224,True,3323):
        raise ValueError('Unexpected physical parent indices')
    return replace(shape,width=3652)
def smoke_offset(shape):
    if (shape.width,shape.actions,shape.extra_at)!=(3652,224,3323):
        raise ValueError('Unknown smoke-clock position')
    return 3429
@contextmanager
def using(sig):
    token=old.scope.set(describe(sig))
    try:yield
    finally:old.scope.reset(token)
signature=old.signature
current=old.current
def tail(version):
    parent,_=registered.get() or (full.card_parent,full.interface_signature())
    with old.for_runtime(parent):return old.tail(version)+206
