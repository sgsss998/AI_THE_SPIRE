"""Claim a Kunai or its linked sapphire key while holding the Ancient Tea Set."""
from dataclasses import replace
from silent_env.observation import schema
from experiments.sa_calibration_round1.actions.chest_candidate import FlexChest
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.treasure_reward_640 import session as chest

RING, TEA, KUNAI = (
    chest.IDS[name] for name in ("RING_OF_THE_SNAKE", "ANCIENT_TEA_SET", "KUNAI")
)
FORGE = schema()["enums"]["Potion"]["BLESSING_OF_THE_FORGE"] + 1


def holders(v):
    return v[23] == 2 and v[32:36] == (RING, 0, TEA, 0) and not any(v[36:112])


opened = _local_dependencies(chest.opening, initial_inventory=holders)


class LinkedKunai(FlexChest):
    __init__ = _local_dependencies(
        chest.ChestRewards.__init__, initial_inventory=holders
    )
    eligible = _local_dependencies(FlexChest.eligible, FLEX=FORGE)
    step = _local_dependencies(FlexChest.step, FLEX=FORGE)


class LinkedKunaiMixin:
    def _capture(self, source):
        if self._ordinary_run and self._reward is None and opened(self._prior, source):
            provider = self._provider
            try:
                rows = chest.bound_rows(provider, provider.peek())
                pair = {(chest.RELIC, KUNAI), (chest.KEY, 2)}
                if pair.issubset(rows):
                    self._reward = LinkedKunai(provider)
            except chest.Unsupported:
                pass
        return super()._capture(source)


def project(engine, frame):
    if frame.done or frame.page != "COMBAT_REWARD":
        return frame
    control = engine._inner.delegate._reward
    if (
        not isinstance(control, LinkedKunai)
        or not control.active
        or control.provider.peek() != control.packet
    ):
        return frame
    view = control.frame().policy
    if (
        frame.state.vector[16:22] not in ((2, 0, 0, 0, 0, 0), (2, FORGE, 0, 0, 0, 0))
        or view.unknown_actions
    ):
        return frame
    known = {
        "native_reward_legal_oracle_partial",
        "inventory_or_claim_actions_unverified",
        chest.SOURCE,
    }
    if (
        set(frame.action_gaps) - known
        or tuple(view.mask189) + (False,) * 4 != frame.supported_actions
    ):
        return frame
    return replace(frame, policy_mask=frame.supported_actions, action_gaps=())
