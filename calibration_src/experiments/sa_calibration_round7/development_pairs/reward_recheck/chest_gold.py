"""A treasure gold bag remains clickable under Ectoplasm and credits zero gold."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...development_rewards.encounters import chests
from ...elite_loot.session import EliteLoot
from ...reward_options import legacy_chests
from ...reward_family.belt_survey import permissions

ECTO = chests.game.relic_id('ECTOPLASM')
BELT = chests.game.relic_id('POTION_BELT')


def receipt(before, after, kind, amount, initial_rng, final_rng):
    if kind == 'relic' and amount == BELT:
        return before[16] <= 3 and legacy_chests.checked(before, after, kind, amount, initial_rng, final_rng)
    if kind == 'gold' and ECTO in dict(chests.game.relics(before)):
        return (amount > 0 and before[:6] == after[:6] and before[10:112] == after[10:112]
                and chests.game.deck(before) == chests.game.deck(after) and initial_rng == final_rng)
    return chests.receipt(before, after, kind, amount, initial_rng, final_rng)


class CheckedChest(chests.Chest):
    _publish = bind(chests.Chest._publish, receipt=receipt)
    step = bind(chests.Chest.step, receipt=receipt)


def install(engine):
    controller = engine._inner.delegate
    previous = controller._capture

    def capture(source):
        before = controller._prior
        result = previous(source)
        old = controller._reward
        if type(old) is not chests.Chest or before is None:
            return result
        has_blocked_gold = ECTO in dict(chests.game.relics(old.p.base)) and any(k == 4 for k, _ in old.rows)
        if not has_blocked_gold and (2, BELT) not in old.rows:
            return result
        extra = chests.opened(before, source)
        if extra is None:
            return result
        try:
            new = CheckedChest(controller._provider, controller._delegate, extra)
        except Unsupported:
            return result
        controller._reward = new
        return previous(source)

    controller._capture = capture
    return engine


def project(frame, engine):
    if (frame.done or frame.page not in ('COMBAT_REWARD','CARD_REWARD') or not frame.action_gaps or
            set(frame.action_gaps) - {'native_reward_legal_oracle_partial','inventory_or_claim_actions_unverified'}):
        return frame
    owner = engine._inner.delegate._reward
    if type(owner) not in (EliteLoot,CheckedChest) or not owner.active or owner.provider.peek() != owner.p:
        return frame
    if owner.p.step_count != frame.engine_steps or owner.p.base != engine._raw.raw_base:
        return frame
    view = owner.frame().policy
    physical = chests.physical(owner.provider, owner.p) if type(owner) is CheckedChest else owner._read()
    permitted = permissions(frame)
    actual = {i for i, on in enumerate(frame.supported_actions) if on}
    if (owner.rows != physical or permitted is None or actual != permitted or set(owner._actions) != permitted
            or view.unknown_actions or tuple(view.mask189) != frame.supported_actions[:189]):
        return frame
    return replace(frame, policy_mask=frame.supported_actions, action_gaps=())
