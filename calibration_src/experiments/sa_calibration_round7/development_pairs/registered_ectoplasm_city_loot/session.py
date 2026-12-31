"""The second-act Shelled Parasite's purse is blocked by Ectoplasm, beside a separate card or Bowl decision."""
from experiments.reward_ui_adapter.adapter import Unsupported, require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_ectoplasm_next_fight import session as prior

class ShelledReward(prior.Chosen):
    def __init__(self, provider, core):
        self.provider, self.core, self.p = provider, core, provider.peek()
        self.rows = self._read()
        require([row[0] for row in self.rows] == [4, 1, 1, 1, 6, 14]
                and self.rows[0][1] == 20 and not any(self.p.base[17:22]),
                'Unverified Shelled Parasite rewards or potion inventory')
        self.bundle, self.memory, self.active = None, set(), True
        self._publish()

def install(engine):
    if getattr(engine, '_registered_shelled_blocked_gold', False):
        return engine
    engine._registered_shelled_blocked_gold = True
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
                or frozenset(dict(prior.base.GAME.relics(v))) != prior.HELD
                or prior.base.GAME.relics(v) != prior.base.GAME.relics(w)
                or prior.base.GAME.deck(v) != prior.base.GAME.deck(w)
                or before.engine_steps + 1 != source.engine_steps):
            return frame
        actors = prior.star.combat.enemy_receipt(engine._source._env, source.engine_steps)
        if len(actors) != 1 or actors[0]['id'] != 'SHELLED_PARASITE' or actors[0]['hp'] or actors[0]['escaping']:
            return frame
        try:
            reward = ShelledReward(owner._provider, owner._delegate)
        except Unsupported:
            return frame
        owner._reward = reward
        return previous(source)

    owner._capture = capture
    return engine

project = bind(prior.star.project, Stars=ShelledReward)
