"""Allow checked out-of-combat potions without changing the twelve physical event cards."""
from dataclasses import replace
from numbers import Integral
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError
from ...match_board.observation import faces
from ...shop_range.followup import effects
from .match import checked, RELICS

original = checked.original
DRINKS = {effects.base.FRUIT, effects.base.BLOOD, effects.BREW}


def drinks(raw):
    v = raw.state.vector
    return {b.policy_id: b.simulator_id for b in raw.bindings
            if 70 <= b.policy_id < 70 + min(int(v[16]), 5)
            and int(v[17+b.policy_id-70]) in DRINKS
            and b.operation == "fixed" and b.simulator_id == 50 + 5*(b.policy_id-70)
            and raw.backend_mask[b.simulator_id]}


class MatchPotionMixin:
    def _start_match(self, previous, frame):
        first = super()._start_match(previous, frame)
        if first is not frame or previous is None or frame.done or frame.page != "DELEGATED":
            return first
        raw, v = self._raw, frame.state.vector
        if (previous.state.vector[6] != 5 or v[5:10] != (20,1,0,3,original.EVENT)
                or raw is not self._source._current or raw.state.vector != v
                or not 0 < v[22] < 96 or not v[23] or len(original.deck(v)) != v[22]
                or not {int(x) for x in v[32:112:2] if x} <= RELICS):
            return first
        uses = drinks(raw)
        available = {i for i,b in enumerate(frame.supported_actions) if b}
        if not uses or available != set(uses) | set(checked.drops(raw)):
            return first
        b = original.read_board(raw, 5)
        if b.first is not None or any(b.card_ids) or b.selectable != tuple(range(12)):
            return first
        self._match_game = original.Match(raw,frame,original.INTRO,5,tuple(v[6:10]))
        return self._match_frame()

    def _match_frame(self):
        frame = super()._match_frame()
        m = self._match_game
        if m.phase == original.COMPLETE or m.raw.raw_base[9] != original.EVENT:
            return frame
        uses = drinks(m.raw)
        if uses:
            mask = tuple(on or i in uses for i,on in enumerate(frame.supported_actions))
            self._current = replace(frame,supported_actions=mask)
        return self._current

    def step(self, action_id, *, frame_id, action_version):
        with self._lock:
            m = getattr(self, "_match_game", None)
            if m is None or action_id not in range(70,75):
                return super().step(action_id,frame_id=frame_id,action_version=action_version)
            raw,e,f=m.raw,self._source._env,self._current
            if (f is None or f.frame_id != frame_id or raw is not self._raw or raw is not self._source._current
                    or f.engine_steps != e.steps or f.engine_steps != raw.engine_steps):
                raise StaleFrameError("The Match and Keep decision has changed")
            if action_version != f.action_version:
                raise InterfaceMismatch("Unexpected Match and Keep action version")
            uses = drinks(raw)
            if (isinstance(action_id,bool) or not isinstance(action_id,Integral)
                    or m.phase == original.COMPLETE or action_id not in uses or not f.supported_actions[action_id]):
                raise UnverifiedSemanticsError("Unavailable potion at the matching table")
            slot,eid = action_id-70, uses[action_id]
            prior,layout = faces(self,f),original.read_board(raw,m.attempts)
            v = raw.state.vector
            brewed = v[17+slot] == effects.BREW
            rng = tuple(effects.reader().streams(e)[0]) if brewed else ()
            if not e.is_valid(eid) or not e.step(eid) or e.steps != raw.engine_steps+1:
                raise InterfaceMismatch("Drinking at the matching table failed")
            post,base=self._refresh(raw,eid)
            w=post.state.vector
            okay=(effects.check_brew(v,w,slot,rng,tuple(effects.reader().streams(e)[0]))
                  if brewed else effects.base.drank(v,w,slot))
            if (not okay or faces(self,base)!=prior or original.read_board(post,m.attempts)!=layout
                    or v[32:898]!=w[32:898]):
                raise InterfaceMismatch("A drink disagreed with its effect or altered the matching table")
            m.raw,m.kernel_frame=post,base
            return self._match_frame()
