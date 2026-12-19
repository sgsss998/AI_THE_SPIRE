"""Original-observed Fairy Potion discard while a Wrist Blade normal reward is open."""
from dataclasses import replace

from experiments.common_relic193.rules import relic_id
from experiments.reward_discard193.session import DiscardReward
from silent_env.observation import schema
from .session import BossReward, RewardEngine, RewardSetup, SUFFIX, inventory, ordinary

WRIST = relic_id("WRIST_BLADE")
FAIRY = schema()["enums"]["Potion"]["FAIRY_POTION"] + 1


class WristDiscard(DiscardReward):
    def _bindings(self):
        ui = self.reward
        policy = ui.frame().policy
        v = policy.base1761
        if (policy.page not in {"COMBAT_REWARD", "CARD_REWARD"} or inventory(v) != (WRIST, 0)
                or v[16:22] != (2, FAIRY, 0, 0, 0, 0)):
            return {}
        packet = ui.checked.provider.peek()
        if (packet != ui.checked.last or packet.step_count != ui._packet.step_count
                or inventory(packet.base) != (WRIST, 0) or packet.base[16:22] != v[16:22]
                or not packet.mask146[75]):
            return {}
        proof = self.core._current
        if proof is None or not any(binding.policy_id == 105 and binding.simulator_id == 75
                                     for binding in proof.action_bindings):
            return {}
        return {105: ("discard", 75)}


class WristRewardSetup(RewardSetup):
    def _capture(self, source):
        frame = super()._capture(source)
        control = self._reward
        if (type(control) is DiscardReward and isinstance(control.reward, BossReward)
                and control.reward.checked.baseline == (WRIST, 0)):
            self._reward = WristDiscard(control.reward, control.core)
            buttons = tuple(map(bool, self._reward.frame().policy.mask189))
            self._current = replace(frame, supported_actions=buttons)
        return self._current


class WristRewardEngine(RewardEngine):
    setup_class = WristRewardSetup

    def _sync(self, frame, proof):
        actual = super()._sync(frame, proof)
        version = actual.state.state_version.removesuffix(SUFFIX) + "+candidate-wrist-fairy-discard-v1" + SUFFIX
        self._current = replace(actual, state=replace(actual.state, state_version=version))
        return self._current


def make_session(engine=None):
    return ordinary(WristRewardEngine() if engine is None else engine)
