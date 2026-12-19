"""Integrate death and rebirth decisions, treasure settlement and a reversible original card preview."""
from dataclasses import replace
from functools import lru_cache

from . import verified_event_and_retain as parent
from .bonfire_offerings import Session as Projection
from .deep_state.historical_routes.current.awakened.retail import rebirth
from .development_pairs.gremlin_thieves import candidate as parties
from .development_pairs.reward_recheck import chest_gold, cleric
from .opening_inventory import version

TAG = '+r7-rebirth-casualties-rewards-and-preview-v73'
battles = parties.wrap(parent)
checks = battles.checks


def make_engine(**kwargs):
    return cleric.install(chest_gold.install(battles.make_engine(**kwargs)))


class Session(Projection):
    def project(self, frame):
        frame = chest_gold.project(frame, self.engine)
        return replace(frame, state=replace(frame.state, state_version=frame.state.state_version + TAG))


def make_session(engine=None):
    engine = make_engine() if engine is None else engine
    return Session(rebirth.attach(battles.make_session(engine)), engine)


@lru_cache
def interface_signature():
    files = ('verified_boss_and_rewards.py', 'deep_state/historical_routes/current/awakened/retail/rebirth.py',
             'development_pairs/reward_recheck/chest_gold.py', 'development_pairs/reward_recheck/cleric.py')
    return version(battles.interface_signature(), make_session, TAG, files)
