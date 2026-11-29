"""Install the retained grid-effect engine before reset, then project its queue at the 3430 decision layer."""
from dataclasses import replace
from functools import lru_cache
from ...bonfire_offerings import Session as Projected
from ...opening_inventory import version
from ..combined_combat import core_entry as underlying
from ..liquid_memory_belt import session as liquid
from ..fixed_bowl import candidate as bowl
parent=bowl.wrap(underlying)
TAG='+r7-bowl-liquid-grid-belt-at-core-v1'
PATH='development_pairs/'
SOURCES=tuple(PATH+n for n in ('combined_combat_belts/core_entry.py','liquid_memory_belt/effects.cpp',
      'liquid_memory_belt/session.py','liquid_memory_belt/candidate.py'))
checks=parent.checks

class Public(Projected):
    def project(self,f):
        frame=liquid.project(f,self.engine)
        return replace(frame,state=replace(frame.state,state_version=frame.state.state_version+TAG))

def make_engine(**kw):return liquid.install(parent.make_engine(**kw))
def make_session(engine=None):
    e=engine if engine is not None else make_engine()
    if not getattr(e,'_liquid_belt_installed',False):liquid.install(e)
    return Public(parent.make_session(e),e)
@lru_cache
def interface_signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
