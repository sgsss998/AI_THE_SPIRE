"""Expose the original Leave screen after a settled, publicly priced 250-gold Neow offer."""
from dataclasses import replace

from experiments.neow_talk_mask193.session import project as original_opening
from experiments.policy_neow_cards.session import page, require
from silent_env.action193 import POLICY_VERSION

VERSION = "+neow-paid-250-gold-v1"
# The third offer records health cost, gold and maximum-health changes in its existing event option fields.
DAMAGE_PRICE = (5, 15, 0, 250, 0, 0, 0, 0, 0)
MAX_HP_PRICE = (20, 0, 0, 250, 0, -6, 0, 0, 0)


def settlement(prior, raw):
    before = prior.state.vector
    if before[334:340] == (9, 16, 6, 0, 0, 1) and before[2988:2997] == DAMAGE_PRICE:
        hp, max_hp = before[0] - before[2989], before[1]
    elif before[334:340] == (9, 16, 3, 0, 0, 1) and before[2988:2997] == MAX_HP_PRICE:
        max_hp = before[1] + before[2993]
        hp = min(before[0], max_hp)
    else:
        return None
    _, proof = original_opening(prior, 'NEOW_OFFERS')
    if proof is None or not proof.game_legal_mask[112]:
        return None
    if raw[:10] != (hp, max_hp, before[2] + before[2991], 0, 1, 20, 5, 0, 10, 0):
        return None
    # The other allowed differences belong to interface widgets replaced by the underlying map.
    if any(raw[begin:end] != before[begin:end] for begin, end in
           ((10, 322), (706, 1769), (1770, 2683), (2748, 2968), (3114, 3118))):
        return None
    result = list(before)
    result[:3] = raw[:3]
    result[322:706] = (8, 0, 0, 0, 0, 1) + (0,) * 378
    result[1769] = 1
    result[2683:2748] = (2,) + (0,) * 64
    result[2968:3114] = (2, 1) + (0,) * 144
    return result


class PaidGoldOpeningMixin:
    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            prior = self._current
            after = super().step(action_id, frame_id=frame_id, action_version=action_version)
            if prior is None or prior.page != 'NEOW_OFFERS' or action_id != 112 or after.page != 'NEOW_RESULT_UNVERIFIED':
                return after
            source = self._legacy._source
            raw = self._raw
            values = settlement(prior, source.state.vector)
            if values is None:
                return after
            require(raw is self._source._current and source is self._inner._current
                    and raw.state.vector == source.state.vector and self._legacy._current is self._bound
                    and self._current is after and after.action_version == prior.action_version == POLICY_VERSION
                    and raw.packet_sha256 == raw.choice_metadata['packet_sha256']
                    and after.engine_steps == source.engine_steps == raw.engine_steps == self._source._env.steps == 1
                    and prior.engine_steps == 0 and source.page == 'DELEGATED' and not source.done,
                    'The opening payment does not belong to the pending map transition')
            result = page(source, 'NEOW_RESULT', values, {110})
            result = self._legacy._cost_projection(self._legacy._version(result))
            published = self._sync(result, None)
            # Two empty potions, no sub-screen, and a single enabled room-dialog button.
            self._current = replace(published, policy_mask=published.supported_actions, action_gaps=())
            return self._current
