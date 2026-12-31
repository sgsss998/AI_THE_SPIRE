"""Bind the public reward/Gym API and legacy worker to the new action contract."""
from contextlib import contextmanager
from operator import index
from dataclasses import replace
from types import SimpleNamespace
from ...seven_runner.geometry import scope
from .edition import wrap

def gym_for(candidate,parent_gym):
    class SilentA20(parent_gym):
        def __init__(self,*,process_master,excluded_seeds=()):
            super().__init__(process_master=process_master,excluded_seeds=excluded_seeds)
            if self.signature!=candidate.parent_edition.interface_signature():
                raise ValueError('Gym belongs to a different roster parent')
            self.module=candidate
            self.signature=candidate.interface_signature()
            self.signature.assert_model_dimensions(index(self.observation_space.shape[0]),index(self.action_space.n))
    return SilentA20

def geometry_for(candidate,parent_geometry):
    parent=candidate.parent_edition
    @contextmanager
    def for_runtime(module):
        if module.make_session is not candidate.make_session or module.interface_signature()!=candidate.interface_signature():
            raise ValueError('Unregistered snake runtime')
        with parent_geometry.for_runtime(parent):yield
    def describe(sig):
        if sig!=candidate.interface_signature():raise ValueError('Unregistered snake signature')
        return replace(parent_geometry.describe(parent.interface_signature()),version=sig.action_version)
    @contextmanager
    def using(sig):
        token=scope.set(describe(sig))
        try:yield
        finally:scope.reset(token)
    return SimpleNamespace(for_runtime=for_runtime,using=using,describe=describe,signature=parent_geometry.signature,
                           current=parent_geometry.current,smoke_offset=parent_geometry.smoke_offset,tail=parent_geometry.tail)
