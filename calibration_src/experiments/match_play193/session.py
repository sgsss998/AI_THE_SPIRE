"""Recreate the original event dialogue and translate CM's compact list to the persistent board."""
from dataclasses import dataclass, replace
from numbers import Integral
from uuid import uuid4

from experiments.action193_grid.session import permitted
from experiments.common_relic193.rules import card_id, relic_id
from experiments.permanent_grid193.session import deck
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION, choice_action
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from silent_env.supplement_producer import _SAFE_ZERO_MISC
from .board import BOARD_SIZE, EVENT, policy_vector, read_board

INTRO, RULES, PLAY, COMPLETE = "MATCH_INTRO", "MATCH_RULES", "MATCH_BOARD", "MATCH_COMPLETE"
PHASE = {INTRO: 0, COMPLETE: 1, RULES: 2, PLAY: 3}
CONTINUE = choice_action(0)
RELICS = frozenset(relic_id(x) for x in ("RING_OF_THE_SNAKE", "FUSION_HAMMER", "BLACK_STAR"))
KNOWN_MISC = frozenset(card_id(name) for name in _SAFE_ZERO_MISC)


@dataclass
class Match:
    raw: object
    kernel_frame: object
    phase: str
    attempts: int
    event_screen: tuple


def button_vector(v, phase, screen):
    out = list(v)
    out[6:10] = screen
    out[29] = -1
    out[322:706] = (8, 0, 0, 0, 0, 1) + (0,)*378
    out[1769] = 1
    out[2683:2748] = (2,) + (0,)*64
    out[2968:3114] = (2, PHASE[phase]) + (0,)*144
    return tuple(out)


def result_of_flip(before, after, selected, prior, post, last):
    old, new = deck(prior), deck(post)
    # The reviewed producer reports this whole group unknown when a new card
    # falls outside its starter-card proof. This flag is not a card-modification value.
    lost_misc_proof = (new[:-1] == old and len(new) == len(old)+1 and new[-1][0] not in KNOWN_MISC
                       and all(cid in KNOWN_MISC for cid, _ in old)
                       and prior[2586:2683] == (2,)+(0,)*96 and post[2586:2683] == (0,)*97)
    if (prior[:3] != post[:3] or prior[3:6] != post[3:6] or prior[10:22] != post[10:22]
            or prior[23:26] != post[23:26] or prior[32:322] != post[32:322]
            or (prior[2586:2683] != post[2586:2683] and not lost_misc_proof)
            or len(old) != prior[22] or len(new) != post[22]):
        raise InterfaceMismatch("A Match and Keep flip changed unrelated resources or hid deck entries")
    if before.first is None:
        if (last or new != old or after.first != selected or not after.card_ids[selected]
                or after.selectable != tuple(i for i in before.selectable if i != selected)):
            raise InterfaceMismatch("First flip must expose exactly the selected face")
    else:
        first_id = before.card_ids[before.first]
        if last:
            second_id = before.card_ids[selected]
            # The final face can disappear during the transition to the map. When it was
            # previously seen we can verify the exact outcome; otherwise verify either legal payout.
            possibilities = (old, old+((first_id, 0),)) if not second_id else (
                old+((first_id, 0),) if second_id == first_id else old,)
            if new not in possibilities:
                raise InterfaceMismatch("Unexpected final pair payout")
            return
        matched = first_id == after.card_ids[selected]
        cells = set(before.selectable)
        if matched:
            cells.remove(selected)
        else:
            cells.add(before.first)
        if (after.first is not None or not after.card_ids[selected]
                or after.selectable != tuple(sorted(cells)) or new != (old+((first_id, 0),) if matched else old)):
            raise InterfaceMismatch("Second flip disagrees with the public pair and deck result")
    if any(i != selected and c != after.card_ids[i] for i, c in enumerate(before.card_ids)):
        raise InterfaceMismatch("An unrelated face changed on the Match and Keep board")


class MatchMixin:
    def reset(self, seed, **kwargs):
        with self._lock:
            self._match_game = None
            return super().reset(seed, **kwargs)

    def reset_fixture(self, request):
        with self._lock:
            self._match_game = None
            return super().reset_fixture(request)

    def _match_frame(self):
        m = self._match_game
        base = m.kernel_frame
        if m.phase == PLAY:
            board = read_board(m.raw, m.attempts)
            v = list(policy_vector(m.raw, m.attempts))
            v[1769] = len(board.selectable)
            v[2968:2970] = (2, PHASE[PLAY])
            # Keep the fixed physical rows, including the visible first face.
            # Iterating their enabled bits recovers the ordered list exposed by CM.
            available = board.bindings()
            if board.first is not None and v[22] == 96:
                # A known mismatch cannot add a card to a full observation of the deck.
                available = {aid: eid for aid, eid in available.items()
                             if board.card_ids[eid-81] not in (0, board.card_ids[board.first])}
            actions = available.keys()
            all_choices = len(board.selectable) == len(available)
        else:
            v = button_vector(base.state.vector, m.phase, m.event_screen)
            actions = (CONTINUE,)
            all_choices = True
        mask = permitted(actions)
        complete = all_choices and v[16] == 2 and not any(v[17:22])
        self._current = replace(base, frame_id=str(uuid4()), page=m.phase,
                                state=replace(base.state, vector=tuple(v)), supported_actions=mask,
                                policy_mask=mask if complete else None,
                                action_gaps=() if complete else ("match_optional_inputs_unverified",))
        return self._current

    def _start_match(self, previous, frame):
        v = frame.state.vector
        if (previous is None or previous.state.vector[6] != 5 or frame.page != "DELEGATED"
                or frame.done or v[6:10] != (1, 0, 3, EVENT) or v[5] != 20
                or self._raw is not self._source._current or self._raw.state.vector != v
                or len(deck(v)) != v[22] or v[23] < 1 or any(c not in RELICS for c in v[32:112:2] if c)
                or any(frame.supported_actions)):
            return frame
        first = read_board(self._raw, 5)
        if first.first is not None or any(first.card_ids) or first.selectable != tuple(range(BOARD_SIZE)):
            raise InterfaceMismatch("Match and Keep should open with twelve unknown cards")
        self._match_game = Match(self._raw, frame, INTRO, 5, tuple(v[6:10]))
        return self._match_frame()

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            m = getattr(self, "_match_game", None)
            if m is None:
                before = self._current
                frame = super().step(action_id, frame_id=frame_id, action_version=action_version)
                return self._start_match(before, frame)
            current = self._current
            if (current is None or frame_id != current.frame_id or self._raw is not m.raw
                    or m.raw is not self._source._current or m.raw.engine_steps != self._source._env.steps):
                raise StaleFrameError("Expected the current Match and Keep decision")
            if action_version != POLICY_VERSION:
                raise InterfaceMismatch("Expected A193 for Match and Keep")
            if (isinstance(action_id, bool) or not isinstance(action_id, Integral) or not 0 <= action_id < ACTION_COUNT
                    or not current.supported_actions[action_id]):
                raise UnverifiedSemanticsError("Unavailable Match and Keep choice")
            if m.phase == COMPLETE:
                self._match_game = None
                self._current = m.kernel_frame
                return self._current
            if m.phase != PLAY:
                m.phase = RULES if m.phase == INTRO else PLAY
                return self._match_frame()

            before = read_board(m.raw, m.attempts)
            eid = before.bindings()[action_id]
            last = before.first is not None and m.attempts == 1
            prior = m.raw
            engine = self._source._env
            self._current = None
            if not engine.is_valid(eid) or not engine.step(eid) or engine.steps != prior.engine_steps+1:
                raise InterfaceMismatch("Public board action did not advance the kernel exactly once")
            raw, frame = self._refresh(prior, eid)
            if before.first is not None:
                m.attempts -= 1
            if last and (frame.page != "DELEGATED" or frame.state.vector[6:10] != (5, 0, 3, 0)):
                raise InterfaceMismatch("Expected the underlying map after the fifth pair")
            after = None if last else read_board(raw, m.attempts)
            result_of_flip(before, after, eid-81, prior.state.vector, raw.state.vector, last)
            m.raw, m.kernel_frame = raw, frame
            m.phase = COMPLETE if last else PLAY
            return self._match_frame()
