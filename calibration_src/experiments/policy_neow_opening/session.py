"""Expose the native Neow Talk before the reviewed four-option Silent A20 opening."""
from dataclasses import replace
from numbers import Integral
from threading import RLock
from uuid import uuid4

from experiments.policy_grid_integration import GridPolicySession
from silent_env.interface import InterfaceMismatch
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

VERSION = "silent-grid-neow-talk-offers-v1"
START, END, COUNT, REFS, VALUES = 322,706,1769,2683,2968
PHASE_TALK, PHASE_OFFERS = 2,0
FIELDS = ("hp_loss","gold_cost","gold_gain","heal","max_hp_delta","damage_chance_percent",
          "relic_chance_percent","card_count")


def terms(bonus,drawback,*,hp,max_hp,gold):
    """Neow.h wire IDs are enum+1. Numeric terms come from reviewed retail NeowReward."""
    if not (1 <= bonus <= 19 and 2 <= drawback <= 7):
        raise InterfaceMismatch("Unknown Neow bonus or cost")
    values = {}
    tenth = max_hp//10
    if drawback == 3:
        values["max_hp_delta"] = -tenth
    elif drawback == 4:
        values["gold_cost"] = gold
    elif drawback == 6:
        values["hp_loss"] = (hp//10)*3
    if bonus in (1,2,3,4,5,6,12,15):
        values["card_count"] = 1
    elif bonus in (13,17):
        values["card_count"] = 2
    elif bonus in (9,18):
        if "max_hp_delta" in values:
            raise InterfaceMismatch("Unexpected simultaneous gain and loss of maximum HP")
        values["max_hp_delta"] = tenth * (1 if bonus==9 else 2)
    elif bonus in (11,16):
        values["gold_gain"] = 100 if bonus == 11 else 250
    return values


def _row(values):
    return [sum(1 << i for i,k in enumerate(FIELDS) if k in values),*[values.get(k,0) for k in FIELDS]]


def _opening(frame):
    v = frame.state.vector
    if (len(v)!=3118 or (v[0],v[1],v[2],v[3],v[4],v[5],v[6],v[7],v[9],v[1697])
            !=(59,66,99,0,1,20,1,0,6,2) or frame.engine_steps or frame.done):
        raise InterfaceMismatch("Reviewed clean four-offer Silent A20 opening required")
    if (v[COUNT]!=16 or set(i for i,b in enumerate(frame.supported_actions) if b)!=set(range(110,114))
            or any(v[346:END])):
        raise InterfaceMismatch("Unrecognized Neow opening shape")
    rows = []
    for i in range(4):
        kind,bonus,drawback,other1,other2,valid = v[START+6*i:START+6*(i+1)]
        if (kind,other1,other2,valid)!=(9,0,0,1) or int(bonus)!=bonus or int(drawback)!=drawback:
            raise InterfaceMismatch("Unknown Neow choice representation")
        rows.append((int(bonus),int(drawback)))
    return rows


def talk(frame):
    _opening(frame)
    v=list(frame.state.vector)
    v[START:END]=[8,0,0,0,0,1]+[0]*(END-START-6)
    v[COUNT]=1
    v[REFS:REFS+65]=[2]+[0]*64
    v[VALUES:VALUES+146]=[2,PHASE_TALK]+[0]*144
    return replace(frame,frame_id=str(uuid4()),state=replace(frame.state,vector=tuple(v),state_version=VERSION),
                   page="NEOW_TALK",policy_mask=None,supported_actions=tuple(i==110 for i in range(189)),
                   action_gaps=("native_neow_optional_controls_not_certified",))


def offers(frame, *, hp_rules_verified=False):
    options = _opening(frame)
    v = list(frame.state.vector)
    v[COUNT] = len(options)
    block = [2,PHASE_OFFERS]
    supported = list(frame.supported_actions)
    gaps = ["native_neow_optional_controls_not_certified"]
    for i,(bonus,drawback) in enumerate(options):
        block.extend(_row(terms(bonus,drawback,hp=int(v[0]),max_hp=int(v[1]),gold=int(v[2]))))
        # Typed Neow arguments: potion count, or number of one-HP combats and enemy HP.
        if bonus in (7,10):
            v[START+6*i+3] = 3
            v[START+6*i+4] = int(bonus == 10)
        if bonus==17 or (not hp_rules_verified and (drawback in (3,6) or bonus==18)):
            # The existing kernel miscalculates these opening amounts or adds an
            # unconditional curse on two transformations. Preserve the true public
            # availability bit in S; the executable subset is strictly smaller.
            supported[110+i] = False
            gaps.append(f"kernel_neow_outcome_unverified_slot_{i}")
    v[VALUES:VALUES+146] = block + [0]*(146-len(block))
    return replace(frame,frame_id=str(uuid4()),state=replace(frame.state,vector=tuple(v),state_version=VERSION),
                   page="NEOW_OFFERS",policy_mask=None,supported_actions=tuple(supported),action_gaps=tuple(gaps))


class NeowPolicySession:
    """Optional outer facade; delegates can layer other reviewed game screens beneath it."""
    def __init__(self, delegate=None):
        self._delegate = GridPolicySession() if delegate is None else delegate
        self._lock = RLock()
        self._current = self._source = None

    def _publish(self,source):
        self._source=source
        self._current=replace(source,state=replace(source.state,state_version=VERSION))
        return self._current

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            self._source=self._current=None
            source=self._delegate.reset(seed,ascension=ascension,final_act=final_act)
            self._source=source
            self._current=talk(source)
            return self._current

    def reset_fixture(self,request):
        with self._lock:
            self._source=self._current=None
            return self._publish(self._delegate.reset_fixture(request))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            f=self._current
            if f is None or frame_id!=f.frame_id or self._source is not self._delegate._current:
                raise StaleFrameError("Current Neow/delegate frame required")
            if type(action_version) is not str or action_version!=POLICY_VERSION:
                raise InterfaceMismatch("Wrong A189 version")
            if (isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<189
                    or not f.supported_actions[action_id]):
                raise UnverifiedSemanticsError("No supported same-frame action")
            if f.page=="NEOW_TALK":
                verify=getattr(self._delegate,"has_verified_neow_hp_rules",None)
                proved=verify(self._source.frame_id) is True if callable(verify) else False
                self._current=offers(self._source,hp_rules_verified=proved)
                return self._current
            self._current=None
            return self._publish(self._delegate.step(int(action_id),frame_id=self._source.frame_id,
                                                     action_version=action_version))
