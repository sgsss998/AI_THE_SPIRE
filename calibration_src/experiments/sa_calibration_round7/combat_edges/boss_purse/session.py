"""Return a single slain Looter's witnessed purse separately from ordinary battle gold."""
from dataclasses import replace
from experiments.reward_sources193.session import double_page, LOOTER
from experiments.reward_mask_parity193.session import SCREENS, project as prove
from experiments.stolen_gold193.session import NongoldProvider
from experiments.reward_ui_adapter.adapter import (
    require,
    Unsupported,
    RewardSession,
    GOLD,
)
from experiments.reward_discard193.session import DiscardReward
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...death_family.thief_rewards import session as thieves
from ...death_family.thief_rewards.observation.build import observer
from ...reward_family import session as ordinary
from ..boss_chest.session import RING, TEA, KUNAI


def inventory(v, *, combat=False):
    if (
        v[4:6] != (1, 20)
        or v[23] != 3
        or v[32:38:2] != (RING, TEA, KUNAI)
        or any(v[38:112])
    ):
        return None
    if v[33] or v[35] or v[37] not in ((0, 1, 2, 3) if combat else (0,)):
        return None
    return v[32:38]


victory = _local_dependencies(ordinary.ordinary, inventory=inventory)


class Layout(thieves.Layout):
    _raw = _local_dependencies(ordinary.Controls._raw, inventory=inventory)

    def __init__(self, provider):
        self.provider = provider
        self.baseline = inventory(provider.peek().base)
        self.last = None


class Purse(NongoldProvider):
    def __init__(self, raw, amount):
        self.raw = raw
        self.layout = Layout(raw)
        packet = self.layout._raw(raw.peek())
        stolen, ordinary, _ = double_page(packet)
        require(
            stolen[1] == amount and amount > 0,
            "Returned purse differs from last living Looter",
        )
        self.gold = [(amount, 1), (ordinary[GOLD][0][1][1], 0)]
        self.peek()

    def without_gold(self, p):
        if p.base[6] == 5:
            require(
                inventory(p.base) == self.layout.baseline,
                "Changed relics on leaving Looter reward",
            )
            return p
        return super().without_gold(self.layout._raw(p))


class PursePage(thieves.ThiefPage):
    def __init__(self, provider, core, amount):
        self.provider = Purse(provider, amount)
        self.core = core
        self.ordinary = RewardSession(self.provider)
        self.controls = DiscardReward(self.ordinary, core)


class SingleLooter:
    def _capture(self, source):
        before = self._prior
        v = source.state.vector
        core = self._provider.backend._env if self._ordinary_run else None
        proof = getattr(self, "_looter_approach", None)
        if (
            self._ordinary_run
            and self._reward is None
            and proof
            and victory(before, source)
            and proof[:2] == (before.engine_steps, v[3])
        ):
            witness = thieves.r3.ordinary.observer().inspect(core)
            rows = witness["rows"]
            if (
                witness["steps"] == source.engine_steps
                and not witness["in_battle"]
                and not witness["alive"]
                and not witness["queue"]
                and not witness["card_queue"]
                and witness["physical_order"] == [0]
                and len(rows) == 1
                and rows[0]["id"] == "LOOTER"
                and rows[0]["hp"] == 0
                and not any(
                    rows[0][k]
                    for k in ("half_dead", "escaping", "will_escape", "targetable")
                )
            ):
                try:
                    self._reward = PursePage(self._provider, self._delegate, proof[2])
                except Unsupported:
                    pass
        self._looter_approach = None
        if (
            core is not None
            and v[6:10] == (9, 1, 5, 0)
            and inventory(v, combat=True)
            and v[993] == LOOTER
            and v[994] > 0
            and v[997:1000] == (0, 0, 1)
            and not any(v[1045:1253])
        ):
            purse = observer().values(core, source.engine_steps, (LOOTER, 0, 0, 0, 0))[
                0
            ]
            self._looter_approach = (source.engine_steps, v[3], purse)
        return super()._capture(source)


def project(engine, f):
    if f.page not in ("COMBAT_REWARD", "CARD_REWARD") or not isinstance(
        engine._inner.delegate._reward, PursePage
    ):
        return f
    v = list(f.state.vector[:3118])
    v[23] = 1
    v[32:112] = [RING, 0] + [0] * 78
    if v[322] == 4 and v[324] == 1 and v[328] != 4:
        v[324] = 0
    result = prove(replace(f, state=replace(f.state, vector=tuple(v))))
    if (
        not result
        or not result.complete_execution
        or result.game_mask != f.supported_actions
    ):
        return f
    return replace(
        f,
        policy_mask=f.supported_actions,
        action_gaps=tuple(g for g in f.action_gaps if g not in SCREENS),
    )
