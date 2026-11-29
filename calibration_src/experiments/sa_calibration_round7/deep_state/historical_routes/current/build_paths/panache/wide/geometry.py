"""Validate the declared legacy parent and expose geometry to seven-position model consumers."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import replace
from experiments.sa_calibration_round7.ordinary_pairs.reward_inventory.map_return.integration import geometry as old_geometry
from experiments.sa_calibration_round7.seven_runner.geometry import scope
from . import compose,edition

registered=ContextVar('r7_panache_registered',default=None)
@contextmanager
def for_runtime(module):
    parent=getattr(module,'panache_parent',None)
    if parent is None or module.interface_signature()!=compose.wrap(parent).interface_signature():
        raise ValueError('Panache edition does not match its parent and source hashes')
    token=registered.set((parent,module.interface_signature()))
    try:yield
    finally:registered.reset(token)

def describe(signature):
    parent,expected=registered.get() or (edition.panache_parent,edition.interface_signature())
    if signature!=expected:raise ValueError('Unregistered Panache observation geometry')
    prev=parent.interface_signature()
    with old_geometry.for_runtime(parent):shape=old_geometry.describe(prev)
    if (signature.observation_dimension,signature.actions,signature.action_version)!=(3446,224,prev.action_version):
        raise ValueError('Panache displaced parent coordinates')
    return replace(shape,width=3446)

def smoke_offset(shape):
    if (shape.width,shape.actions,shape.extra_at)!=(3446,224,3323):raise ValueError('Unregistered physical layout')
    return 3429
@contextmanager
def using(signature):
    token=scope.set(describe(signature))
    try:yield
    finally:scope.reset(token)

signature=old_geometry.signature
current=old_geometry.current
def tail(version):
    item=registered.get() or (edition.panache_parent,edition.interface_signature())
    if version!=item[1].action_version:
        raise ValueError('Unregistered action version in Panache layout')
    return 16
