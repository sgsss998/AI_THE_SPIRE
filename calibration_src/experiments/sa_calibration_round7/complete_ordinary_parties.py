"""Keep all existing public targeting and only expose verified additional combat or chest actions."""
from dataclasses import replace
from functools import lru_cache
from . import matching_relic_sets as prior
from .deep_state.hand_casualties.candidate import wrap as hand
from .ordinary_pairs import targets,chest
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG='+r7-ordinary-casualties-and-burner-v66'
parent=hand(prior)
checks=parent.checks

def make_engine(*,neow_curse_timing='settled'):
    return chest.install(parent.make_engine(neow_curse_timing=neow_curse_timing))

class Session(Projected):
    def project(self,f):
        f=chest.old.core.project(f,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(targets.attach(parent.make_session(engine)),engine)

@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('complete_ordinary_parties.py','ordinary_pairs/targets.py','ordinary_pairs/chest.py'))
