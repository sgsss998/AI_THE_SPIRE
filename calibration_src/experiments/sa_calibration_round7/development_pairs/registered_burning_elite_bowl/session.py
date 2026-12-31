"""Recognize the live Singing Bowl alternative on the registered Astrolabe/stone elite reward."""
from ...event_results.session import relic_id, relics
from ...reward_carry.emerald import Emerald
from ..discovery_mechanics.elite_bowl import Bowl, BOWL

PAIR = {relic_id('ASTROLABE'), relic_id('ODDLY_SMOOTH_STONE')}

def install(engine):
    if getattr(engine, '_registered_astrolabe_elite_bowl', False):
        return engine
    owner = engine._inner.delegate
    capture = owner._capture

    def sync(source):
        frame = capture(source)
        reward = owner._reward
        if frame.page == 'COMBAT_REWARD' and type(reward) is Emerald:
            kinds = [int(row[0]) for row in reward.rows]
            if (set(dict(relics(reward.p.base))) == PAIR
                    and kinds == [4, 1, 1, 1, 2, 5, 3, 6]
                    and reward.rows[4][:2] == (2, BOWL)):
                owner._reward = Bowl(reward.provider, reward.core)
                return capture(source)
        return frame

    owner._capture = sync
    engine._registered_astrolabe_elite_bowl = True
    return engine

def project(frame, engine):
    return frame
