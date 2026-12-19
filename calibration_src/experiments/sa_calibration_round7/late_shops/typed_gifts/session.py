"""Merchant potion and card gifts with typed upgrade hooks in the first two A20 acts."""
from dataclasses import replace
from numbers import Integral

from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError

from .. import session as stock
from ..egg_shelves.session import EGGS
from ..gifts import session as bottles
from ..gifts.orrery import SAFE
from ...shop_orrery import session as bundles
from ...shop_orrery.kernel import reader

HELD = SAFE | EGGS.keys()
OP = 'r7_typed_shop_gift'


def receipt(env, before, slot, source):
    item = int(stock.row_at(before, slot)[1])
    after = tuple(env.observe())
    if item == bottles.POT:
        contents, following = bottles.roll(source)
        if not bottles.offer(before, after, slot) or bottles.effects.reader().streams(env)[0] != following:
            return None
        rows = [(3, card, 0, 0, 0, 1) for card in contents]
    else:
        if not bundles.purchase(before, after, slot):
            return None
        rows = [after[322+n*6:328+n*6] for n in range(15)]
        if any(r[0] != 1 or r[1] <= 0 or r[2] not in (0,1) or r[3:] != (n//3,0,1) for n,r in enumerate(rows)):
            return None
        contents = None
    expected = tuple(x for row in (*rows,(6,0,0,0,0,1)) for x in row)
    if after[322:322+len(expected)] != expected or any(after[322+len(expected):706]):
        return None
    return contents, expected, tuple(reader().random_state(env))


def install(engine):
    inner = engine._inner
    owner, src = inner.delegate, inner._core._session
    original_shelf, original_capture, original_step = inner._shelf, owner._capture, inner.step
    pending = None

    def capture(frame):
        nonlocal pending
        if pending and frame.state.vector[6] == 2 and owner._reward is None:
            before, slot, pot_rng, trial = pending
            actual = receipt(src._env, before, slot, pot_rng)
            bundles.require(actual == trial, 'Merchant gifts changed during purchase')
            contents = actual[0]
            if contents is None:
                owner._reward = bundles.Orrery(owner._provider, owner._delegate)
            else:
                owner._reward = bottles.Cauldron(owner._provider, owner._delegate, contents)
            pending = None
        return original_capture(frame)

    def shelf():
        frame = original_shelf()
        raw, v = src._current, inner._parent.state.vector
        if (frame.page != 'SHOP_SCREEN' or frame.action_gaps != (stock.stock.GAP,) or v[4] not in (1,2)
            or v[5:10] != (20,8,0,1,0) or raw.engine_steps != frame.engine_steps
            or raw.packet_sha256 != raw.choice_metadata.get('packet_sha256') or not 0 < v[22] <= 90):
            return frame
        held = set(dict(stock.stock.relics(v)))
        rows = stock.shop_rows(v)
        rights = stock.rights(v, rows)
        if not rights or not held <= HELD:
            return frame
        added = False
        for pos, (slot, row) in enumerate(rows):
            aid, eid = 110+pos, 81+slot
            if (aid in inner._commands or row[0] != 2 or row[1] not in (bottles.POT, bundles.ORRERY)
                or row[1] in held or not row[5] or (row[1] == bottles.POT and stock.stock.SOZU in held)):
                continue
            choice = raw.choice_metadata['choices'][slot]
            if (choice['slot'] != slot or not choice['legal'] or not choice['described'] or choice['sim_action'] != eid
                or not raw.backend_mask[eid] or choice['parameters'] != row[1:5] or choice['source_ref']['container'] != 'displayed_shop_slots'
                or not any(b.operation == 'shop_internal_slot' and (b.choice_row,b.simulator_id) == (slot,eid) for b in raw.bindings)):
                continue
            pot_rng = bottles.effects.reader().streams(src._env)[0] if row[1] == bottles.POT else None
            clone = src._env.clone()
            if not clone.is_valid(eid) or not clone.step(eid):
                continue
            proof = receipt(clone, v, slot, pot_rng)
            if proof is not None:
                inner._commands[aid] = (OP, slot, pot_rng, proof)
                added = True
        if not added:
            return frame
        mask = tuple(a in inner._commands for a in range(len(frame.supported_actions)))
        complete = set(inner._commands) == rights
        inner._current = replace(frame, supported_actions=mask, policy_mask=mask if complete else None, action_gaps=() if complete else frame.action_gaps)
        return inner._current

    def step(a, *, frame_id, action_version):
        nonlocal pending
        with inner._lock:
            op = inner._commands.get(a) if isinstance(a, Integral) and not isinstance(a, bool) else None
            if not isinstance(op, tuple) or op[0] != OP:
                return original_step(a, frame_id=frame_id, action_version=action_version)
            if inner._current is None or inner._current.frame_id != frame_id or owner._current is not inner._parent:
                raise StaleFrameError('Merchant offer has changed')
            bundles.require(action_version == POLICY_VERSION, 'Current merchant action contract required')
            owner._provider.peek()
            pending = (inner._parent.state.vector, *op[1:])
            try:
                after = inner._execute(op[1])
                bundles.require(isinstance(owner._reward, bundles.Orrery) and after.page == 'COMBAT_REWARD', 'Missing original gift page')
                return inner._sync(after)
            finally:
                pending = None

    owner._capture, inner._shelf, inner.step = capture, shelf, step
    return engine
