"""Expose reviewed, target-safe input after a Fungi Beast's death effect has reached the player."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from numbers import Integral

from experiments.compact_transitions193 import TransitionSession
from experiments.death_semantics193.session import SettledSession as Previous, STRIKE
from experiments.public_hand_fees.session import SUFFIX
from experiments.runtime_death_boundary import session as old
from silent_env.interface import InterfaceMismatch
from silent_env.native_observation import BLOCKS
from silent_env.observation import schema

HERE = Path(__file__).resolve().parent
BUILD = HERE/'build/da07865d-d560-4731-8c7c-c3833dc1853a/BUILD.json'
PIN = '4c1215dcc9337e941621aff470a6b3363c1c944827c13e2e5f605e593c27b747'
FEATURE = '+spore-public-history-and-terminal-v1'
SPORE_APPLIED = 'spore_effect_applied_player_input'
FUNGI = old.IDS['FUNGI_BEAST'] + 1
SPIKE = old.IDS['SPIKE_SLIME_M'] + 1
RING = schema()['enums']['RelicId']['RING_OF_THE_SNAKE'] + 1
VULNERABLE = BLOCKS['player']['offset'] + 13


@lru_cache(maxsize=1)
def observer():
    return old.load_extension(BUILD, PIN)


def monster(v, slot):
    start = old.START + old.WIDTH*slot
    return v[start:start+old.WIDTH]


def strike_target(v, action):
    if isinstance(action, bool) or not isinstance(action, Integral) or not 10 <= action < 30:
        return None
    action = int(action)
    hand_slot = action % 10
    if v[1253+6*hand_slot] != STRIKE:
        return None
    return action//10-1


def receipt(before, after, action, prior):
    """Carry only a public witnessed lethal strike and its visible spore effect within the current turn."""
    if before is None or before.page != after.page or after.page != 'DELEGATED' or before.done or after.done:
        return None
    v, w = before.state.vector, after.state.vector
    if (v[3:10] != w[3:10] or v[4:10] != (1,20,9,1,5,0) or v[902] != w[902]
            or v[23] != w[23] or v[23] != 1 or v[32] != w[32] or w[32] != RING
            or w[:2] != v[:2] or w[901] != v[901]-1 or v[3] <= 0):
        return None
    rows = [monster(w,j) for j in range(5)]
    if {r[0] for r in rows[:2]} != {FUNGI,SPIKE} or any(r[0] for r in rows[2:]):
        return None
    slot = next(j for j in (0,1) if rows[j][0] == FUNGI)
    dead, live = rows[slot], rows[1-slot]
    a, b = monster(v,slot), monster(v,1-slot)
    if (dead[1] != 0 or dead[3:10] != (0,1,0,0,0,0,0) or dead[37] != 2
            or any(x for i,x in enumerate(dead[10:],10) if i not in (21,37))
            or not (live[1] > 0 and live[4:7] == (0,0,1) and live[7] and live[8] > 0)
            or a[0] != dead[0] or a[2] != dead[2] or a[21:] != dead[21:]
            or b[0] != live[0] or b[2] != live[2] or b[4:7] != (0,0,1)
            or any(live[10:]) or w[VULNERABLE] != 2):
        return None
    mark = (int(slot), dead[2], dead[21], dead[37], live[0], live[2], w[3], w[902])
    clicked = strike_target(v,action)
    if a[6] == 1 and a[1] > 0 and a[3:6] == (0,0,0) and v[VULNERABLE] == 0:
        if clicked == slot and b[1] == live[1]:
            return mark
    elif prior == mark and a == dead and v[VULNERABLE] == w[VULNERABLE]:
        if clicked == 1-slot and 0 < live[1] < b[1]:
            return mark
    return None


class SettledSession(Previous):
    def _clear_memory(self):
        super()._clear_memory()
        self._spore_receipt = None

    def _publish(self, frame):
        previous = self._source
        history = self._spore_receipt
        current = super()._publish(frame)
        mark = None
        if self.phase == old.UNKNOWN and self._parent._current is frame:
            src = self._backing._source
            raw = src._current
            v = frame.state.vector
            if (raw is not None and raw is self._backing._raw and v == self._backing._current.state.vector
                    and raw.engine_steps == frame.engine_steps == self._backing._current.engine_steps
                    and tuple(raw.raw_base[old.START:old.START+5*old.WIDTH]) == v[old.START:old.START+5*old.WIDTH]):
                mark = receipt(previous, frame, self._last_action, self._spore_receipt)
                if mark:
                    slot, maximum, strength, _, _, living_max, *_ = mark
                    living_hp = monster(v,1-slot)[1]
                    if not observer().settled(src._env,frame.engine_steps,slot,int(maximum),int(living_hp),
                                               int(living_max),int(strength),int(v[VULNERABLE])):
                        mark = None
        self._spore_receipt = mark
        if mark:
            slot = mark[0]
            targets = (*range(10+10*slot,20+10*slot),*range(75+slot*5,80+slot*5))
            if any(frame.supported_actions[i] or (frame.policy_mask and frame.policy_mask[i]) for i in targets):
                raise InterfaceMismatch('The dead Fungi Beast remains targetable')
            # Only strike the surviving opponent or end the turn. This capture lacks a full native action oracle.
            supported = tuple(bit and (i == 170 or strike_target(v,i) == 1-slot)
                              for i,bit in enumerate(frame.supported_actions))
            if supported[170]:
                self.phase = SPORE_APPLIED
                current = replace(current, supported_actions=supported, policy_mask=None,
                                  action_gaps=(*frame.action_gaps,'spore_full_mask_unverified'))
        if frame.done and history is not None and self._last_action == 170:
            current = self._project_terminal(previous, current, history)
        version = current.state.state_version.removesuffix(SUFFIX) + FEATURE + SUFFIX
        self._current = replace(current,state=replace(current.state,state_version=version))
        return self._current


    def _project_terminal(self, previous, frame, mark):
        # On the retail defeat screen the dead monster is absent and no monster status icons render.
        # Keep both retained values in the unmodified backing game for the audit.
        v = frame.state.vector
        env = self._backing._source._env
        oldv = previous.state.vector
        slot, maximum, strength, spores, living_id, living_max, floor, turn = mark
        d, a = monster(v,slot), monster(v,1-slot)
        if (not env.done or not env.lost or env.won or v[0] != 0 or frame.engine_steps != env.steps
                or v[31] != schema()['enums']['GameOutcome']['PLAYER_LOSS']
                or any(env.mask()) or frame.policy_mask is None or any(frame.policy_mask) or any(frame.supported_actions)
                or v[3] != floor or v[4:10] != oldv[4:10] or oldv[902] != turn
                or d[0:7] != (FUNGI,0,maximum,0,1,0,0) or d[21] != strength or d[37] != spores
                or d != monster(oldv,slot) or a[0] != living_id or a[2] != living_max or a[1] <= 0
                or a[4:7] != (0,0,1) or v[VULNERABLE] != oldv[VULNERABLE] or v[VULNERABLE] != 2):
            return frame
        public = list(v)
        public[old.START+slot*old.WIDTH+21] = 0
        public[old.START+slot*old.WIDTH+37] = 0
        return replace(frame,page='GAME_OVER',state=replace(frame.state, vector=tuple(public)))


def attach(session):
    """Install before reset on the displayed session's existing game. No extra Env or reset."""
    owner = session
    visited = set()
    while not isinstance(owner, TransitionSession):
        if id(owner) in visited or not hasattr(owner,'delegate'):
            raise TypeError('Expected the paired Silent transition session')
        visited.add(id(owner))
        owner = owner.delegate
    if type(owner.pages) is not Previous or owner._frame is not None or owner.pages._current is not None:
        raise InterfaceMismatch('Expected a fresh, known death settlement owner')
    owner.pages = SettledSession(delegate=owner.pages._parent,backing=owner.backing)
    return session
