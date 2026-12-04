"""Use the physically tested discard, retain, bonfire and ordinary bowl reward together."""
from dataclasses import replace
from functools import lru_cache
from . import verified_modifiers_and_card_identity as previous
from .bonfire_offerings import Session as Projected
from .opening_inventory import version
from .development_pairs.death_survey import candidate as discard
from .development_pairs.following_bowl import session as bowl
from .deep_state.historical_routes.current.build_paths.bonfire import session as gift
from .deep_state.historical_routes.current.build_paths.fairy.retain import session as retain

parent=discard.wrap(previous)
checks=parent.checks
TAG='+ordinary-bowl-reward-and-late-decisions-v1'
SOURCES=('verified_death_and_bowl_rewards.py','development_pairs/following_bowl/session.py',
         'deep_state/historical_routes/current/build_paths/bonfire/session.py','deep_state/historical_routes/current/build_paths/fairy/retain/session.py')
def make_engine(**options):
    return bowl.install(gift.install(parent.make_engine(**options)))
class Public(Projected):
    def project(self,frame):
        result=bowl.project(frame,self.engine)
        return replace(result,state=replace(result.state,state_version=result.state.state_version+TAG))
def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Public(retain.attach(parent.make_session(engine)),engine)
@lru_cache
def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,SOURCES)
