"""A purse, a three-card reward and Singing Bowl after witnessed second-act ordinary fights."""
from experiments.reward_ui_adapter.adapter import Unsupported, require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_ectoplasm_next_fight import session as first

OBSERVED_MONSTERS = frozenset(('CHOSEN', 'SHELLED_PARASITE', 'SNAKE_PLANT'))

class CityReward(first.Chosen):
    def __init__(self, provider, core):
        self.provider, self.core, self.p = provider, core, provider.peek()
        self.rows = self._read()
        require([row[0] for row in self.rows] == [4, 1, 1, 1, 6, 14]
                and 10 <= self.rows[0][1] <= 20 and not any(self.p.base[17:22]),
                'Unverified ordinary city reward inventory')
        self.bundle, self.memory, self.active = None, set(), True
        self._publish()

def install(engine):
    if getattr(engine, '_registered_city_blocked_purse', False):
        return engine
    engine._registered_city_blocked_purse = True
    owner = engine._inner.delegate
    previous = owner._capture
    def capture(source):
        before = owner._prior
        frame = previous(source)
        if not before or frame.page != 'REWARD_UNVERIFIED' or owner._reward is not None or source.done:
            return frame
        v, w = before.state.vector, source.state.vector
        if (v[5:10] != (20, 9, 1, 5, 0) or w[5:10] != (20, 2, 0, 5, 0)
                or v[:6] != w[:6] or w[4] != 2 or w[0] <= 0
                or frozenset(dict(first.base.GAME.relics(v))) != first.HELD
                or first.base.GAME.relics(v) != first.base.GAME.relics(w)
                or first.base.GAME.deck(v) != first.base.GAME.deck(w)
                or before.engine_steps + 1 != source.engine_steps):
            return frame
        actors = first.star.combat.enemy_receipt(engine._source._env, source.engine_steps)
        if len(actors) != 1 or actors[0]['id'] not in OBSERVED_MONSTERS or actors[0]['hp'] or actors[0]['escaping']:
            return frame
        try:
            reward = CityReward(owner._provider, owner._delegate)
        except Unsupported:
            return frame
        owner._reward = reward
        return previous(source)
    owner._capture = capture
    return engine

project = bind(first.star.project, Stars=CityReward)
