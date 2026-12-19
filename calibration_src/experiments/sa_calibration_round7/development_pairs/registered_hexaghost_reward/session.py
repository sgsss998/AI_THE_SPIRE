"""Restore independently checked Act I boss rewards when Courier accompanies Pandora's Box."""
from dataclasses import replace

from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...advanced_choices import rewards as menus
from ...development_rewards.encounters import session as room
from ...development_rewards.late_gaps import box_boss
from ...ordinary_pairs.reward_inventory.session import GAPS
from ...shop_range import session as potions

COURIER = room.game.relic_id('THE_COURIER')
PANDORA = box_boss.box.BOX


def eligible(v):
    inventory = room.game.relics(v)
    held = set(dict(inventory))
    allowed = room.prev.KNOWN | {PANDORA, COURIER}
    return (v[3:6] == (16, 1, 20) and 0 < len(held) == len(inventory) < 40 and
            {PANDORA, COURIER} <= held <= allowed and not held.intersection(room.prev.SCOPE_EXCEPTIONS))


class Stock(room.Room):
    __init__ = bind(room.Room.__init__, held=eligible)


class Award(room.Boss):
    __init__ = bind(room.Boss.__init__, Room=Stock)


def install(engine):
    if getattr(engine, '_checked_hexaghost_award', False):
        return engine
    owner = engine._inner.delegate
    previous = owner._capture

    def capture(source):
        prior = owner._prior
        frame = previous(source)
        if (frame.page != 'REWARD_UNVERIFIED' or owner._reward is not None or prior is None
                or source.done or prior.engine_steps + 1 != source.engine_steps):
            return frame
        before, after = prior.state.vector, source.state.vector
        if (before[6:10] != (9, 1, 7, 0) or after[6:10] != (2, 0, 7, 0)
                or before[3:6] != after[3:6] or not after[0] or not eligible(after)
                or room.game.deck(before) != room.game.deck(after)
                or room.game.relics(before) != room.game.relics(after)):
            return frame
        actors = room.enemy_receipt(engine._source._env, source.engine_steps)
        if len(actors) != 1 or actors[0]['id'] != 'HEXAGHOST' or actors[0]['hp'] != 0:
            return frame
        try:
            owner._reward = Award(owner._provider, owner._delegate)
        except Unsupported:
            return frame
        return previous(source)

    owner._capture = capture
    engine._checked_hexaghost_award = True
    return engine


def project(frame, engine):
    owner = engine._inner.delegate._reward
    if (type(owner) is not Award or frame.page not in ('COMBAT_REWARD', 'CARD_REWARD')
            or set(frame.action_gaps) - GAPS or owner.frame().policy.unknown_actions):
        return frame
    state = frame.state.vector
    shown = [state[j:j+6] for j in range(322, 706, 6) if state[j] and not state[j+4]]
    if menus.vouchers(frame, owner) != shown:
        return frame
    rights = {110+i for i in range(len(shown))} | {177 if frame.page == 'CARD_REWARD' else 171}
    for i, potion in enumerate(state[17:17+int(state[16])]):
        if not potion:
            continue
        if potion not in potions.POTION_IDS or potion in potions.OUTSIDE:
            return frame
        rights.add(105+i)
    offered = {i for i, enabled in enumerate(frame.supported_actions) if enabled}
    if rights != offered or rights != set(owner._actions):
        return frame
    return replace(frame, policy_mask=frame.supported_actions, action_gaps=())
