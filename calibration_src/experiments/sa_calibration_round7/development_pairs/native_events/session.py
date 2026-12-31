"""Preserve the original separation between entering a room, choosing an outcome and leaving it."""
from dataclasses import replace
from numbers import Integral
from uuid import uuid4

from experiments.sa_calibration_round2.events.quotes import EVENTS
from silent_env.runtime import InterfaceMismatch, StaleFrameError, UnverifiedSemanticsError
from ...decision_details import Session as Owner
from ...shop_range import session as belt

FACE = EVENTS['FACE_TRADER'] + 1
OOZE = EVENTS['SCRAP_OOZE'] + 1
TAG = '+r7-native-room-decisions-v75'


def offered(frame):
    return {i for i, ok in enumerate(frame.supported_actions) if ok}


def phase_after(before, action, current):
    b, v = before.state.vector, current.state.vector
    if current.done:
        return None
    if b[6] == 5 and v[6:10] == (1, 0, 3, FACE) and {110,111,112} <= offered(current):
        return 'FACE_INTRO'
    if b[3:6] != v[3:6] or v[6] != 5 or before.page != 'DELEGATED':
        return None
    if b[6:10] == (1,0,3,OOZE):
        if (action == 111 and b[:3] == v[:3]) or (action == 110 and v[23] == b[23] + 1):
            return 'OOZE_LEAVE'
    if b[6:10] == (1,0,3,FACE) and action in (110,111,112):
        return 'FACE_LEAVE'
    if b[6:10] == (7,0,2,0) and 110 <= action < 117:
        choices = [b[k:k+6] for k in range(322,364,6) if b[k] == 10 and b[k+5]]
        index = action - 110
        if index < len(choices) and choices[index][1] in (0,2):
            return 'REST_PROCEED'
    return None


class Session(Owner):
    def __init__(self, delegate, engine):
        super().__init__(delegate,engine)
        self.stage = None
        self.original = self.public = None

    def emit(self, frame):
        self.original = frame
        state = frame.state
        if self.stage:
            rest = self.stage == 'REST_PROCEED'
            first = self.stage == 'FACE_INTRO'
            v = list(state.vector)
            v[6:10] = (7,0,2,0) if rest else (1,0,3,OOZE if self.stage=='OOZE_LEAVE' else FACE)
            v[322:706] = [0]*384 if rest else [8,0,0,0,0,1]+[0]*378
            v[1769] = 0 if rest else 1
            if not rest:
                v[2683:2748] = [2]+[0]*64
                v[2968:3114] = [2,int(not first)]+[0]*144
            button = 171 if rest else 110
            physical = offered(frame)
            controls = {button} | {a for a in physical if 70<=a<75 or 105<=a<110}
            expected = {button}
            for slot, item in enumerate(v[17:17+int(v[16])]):
                if item:
                    expected.add(105+slot)
                    if item in belt.OUTSIDE:
                        expected.add(70+slot)
            mask = tuple(i in controls for i in range(len(frame.supported_actions)))
            complete = controls == expected and all(not item or item in belt.POTION_IDS for item in v[17:17+int(v[16])])
            frame = replace(frame,frame_id=uuid4().hex,page=self.stage,supported_actions=mask,
                            policy_mask=mask if complete else None,action_gaps=() if complete else ('room_interlude_belt_unverified',))
            state = replace(state,vector=tuple(v))
        self.public = replace(frame,state=replace(state,state_version=state.state_version+TAG))
        return self.public

    def reset(self,*args,**kwargs):
        with self._lock:
            self.stage = None
            return self.emit(self.delegate.reset(*args,**kwargs))

    def reset_fixture(self,*args,**kwargs):
        with self._lock:
            self.stage = None
            return self.emit(self.delegate.reset_fixture(*args,**kwargs))

    def step(self, action_id, *, frame_id, action_version, **kwargs):
        with self._lock:
            before = self.public
            if before is None or before.frame_id != frame_id:
                raise StaleFrameError('Expired room decision')
            if before.action_version != action_version:
                raise InterfaceMismatch('Different room action version')
            if isinstance(action_id,bool) or not isinstance(action_id,Integral) or action_id not in offered(before):
                raise UnverifiedSemanticsError('Action unavailable in this room phase')
            if self.stage and action_id == (171 if self.stage=='REST_PROCEED' else 110):
                self.stage = None
                return self.emit(self.original)
            new = self.delegate.step(action_id, frame_id=self.original.frame_id, action_version=self.original.action_version, **kwargs)
            if self.stage is None:
                self.stage = phase_after(before, action_id, new)
            return self.emit(new)

    def real_action_mask(self, *, frame_id):
        if self.public is None or self.public.frame_id != frame_id:
            raise StaleFrameError('Expired room action mask')
        return self.public.policy_mask
