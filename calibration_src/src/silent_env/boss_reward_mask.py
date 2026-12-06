"""Original reward controls after obtaining one of the reviewed passive boss relics."""
from dataclasses import replace

from experiments.golden_loot193.session import IdolMaskSession
from experiments.reward_frontier_640.session import inventory
from experiments.reward_mask_parity193.session import SCREENS, project


class BossRewardMaskSession(IdolMaskSession):
    def _publish(self, frame, ordinary):
        frame = super()._publish(frame, ordinary)
        values = frame.state.vector
        held = inventory(values)
        if self._proof or not self._active or not held or held[1] != 0:
            return frame
        # Inventory is checked independently by the reward provider on each transition.
        # These relics change payouts or the number of cards; the screen still supplies
        # the ordinary row, Skip, Proceed and potion-slot controls.
        plain = list(values)
        plain[23] = 0
        plain[32:112] = [0] * 80
        proof = project(replace(frame, state=replace(frame.state, vector=tuple(plain))))
        if proof is None:
            return frame
        self._proof = proof
        gaps = tuple(g for g in frame.action_gaps if g not in SCREENS)
        if not proof.complete_execution:
            gaps += ("real_reward_inventory_actions_lack_verified_transitions",)
        self._frame = replace(frame, policy_mask=proof.game_mask if proof.complete_execution else None,
                              action_gaps=gaps)
        return self._frame
