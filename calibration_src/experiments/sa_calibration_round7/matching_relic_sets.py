"""Combine relic groups already checked for the physical Match and Keep board."""
from dataclasses import replace
from functools import lru_cache
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import physical_campaigns as parent
from .match_inventory import session as latest
from .combat_edges.campaign_stops import match as prior
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG='+r7-combined-matching-relics-v65'
install=bind(latest.install,RELICS=latest.RELICS|prior.RELICS)

def make_engine(*,neow_curse_timing='settled'):
    return install(parent.make_engine(neow_curse_timing=neow_curse_timing))

class Session(Projected):
    def project(self,f):
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)

@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,('matching_relic_sets.py','match_inventory/session.py',
        'combat_edges/campaign_stops/match.py','combat_edges/campaign_stops/match_potions.py','match_board/session.py'))

checks=parent.checks
