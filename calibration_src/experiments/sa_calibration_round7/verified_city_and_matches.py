"""Combine independently verified permanent-card, event, reward, and late-combat decisions."""
from dataclasses import replace
from functools import lru_cache
from . import process_room_and_chest as previous
from .bonfire_offerings import Session as Projected
from .opening_inventory import version
from .development_pairs.discovery_boundaries import candidate as camp
from .development_pairs.discovery_mechanics import elite_bowl,match_edition
from .development_pairs.city_boundaries import candidate as city
from .deep_state.historical_routes.current.build_paths.mass import session as parasite
from .deep_state.historical_routes.current.build_paths.fairy import session as fairy

gates=city.wrap(camp.wrap(match_edition.wrap(elite_bowl.wrap(previous.potions))))
TAG='+writhing-mass-reward-and-awakened-fairy-v1'
SOURCES=('verified_city_and_matches.py','deep_state/historical_routes/current/build_paths/mass/session.py',
         'deep_state/historical_routes/current/build_paths/fairy/session.py')
checks=gates.checks
def make_engine(**options):
    return parasite.install(gates.make_engine(**options))
class Public(Projected):
    def project(self,frame):
        result=parasite.project(frame,self.engine)
        return replace(result,state=replace(result.state,state_version=result.state.state_version+TAG))
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return Public(fairy.attach(gates.make_session(e)),e)
@lru_cache
def interface_signature():
    return version(gates.interface_signature(),make_session,TAG,SOURCES)
