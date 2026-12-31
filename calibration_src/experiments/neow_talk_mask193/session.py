"""Complete semantic A193 masks for the normal reset and first Neow Talk only."""
from dataclasses import dataclass,replace
from numbers import Integral
from threading import RLock

from silent_env.action193 import ACTION_COUNT,POLICY_VERSION,choice_action
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError

TALK='NEOW_TALK'
OFFERS='NEOW_OFFERS'
VERSION='silent-neow-opening-legal-a193-v1'
EXISTING_GAP='native_neow_optional_controls_not_certified'
DECK=tuple(x for card in (16,*([320]*5),*([103]*5),326,230) for x in (card,0))+(0,)*(192-26)
COMMON=(59,66,99,0,1,20,1,0,10,6,-1,-1,0,0,0,19,2,0,0,0,0,0,13,1)


@dataclass(frozen=True)
class Proof:
    game_legal_mask:tuple
    all_executable:bool
    phase:str


def project(frame,phase):
    """An opening must originate from a successful standard reset; fixture and replay frames have no phase."""
    if phase not in (TALK,OFFERS) or frame.page!=phase or frame.done or frame.engine_steps!=0:
        return frame,None
    v=frame.state.vector
    if (frame.action_version!=POLICY_VERSION or len(v)!=3118 or len(frame.supported_actions)!=ACTION_COUNT
            or v[:15]!=COMMON[:15] or v[15] not in (19,20,21) or v[16:24]!=COMMON[16:] or v[32:112]!=(126,0)+(0,)*78 or v[706:898]!=DECK
            or v[1761:1769]!=(2,1,13,0,0,0,0,0) or v[1770:1774]!=(0,2,0,0)):
        return frame,None
    count=1 if phase==TALK else 4
    if v[1769]!=count or any(v[322+6*count:706]) or v[2968:2970]!=(2,2 if phase==TALK else 0):
        return frame,None
    if phase==TALK:
        if v[322:328]!=(8,0,0,0,0,1):
            return frame,None
    else:
        ranges=[(range(1,7),(2,)),(range(7,12),(2,)),(range(12,19),range(3,7)),((19,),(7,))]
        for i,(bonuses,costs) in enumerate(ranges):
            kind,bonus,cost,count1,count2,visible=v[322+6*i:328+6*i]
            if (kind!=9 or bonus not in bonuses or cost not in costs or visible!=1
                    or count1!=(3 if bonus in (7,10) else 0) or count2!=int(bonus==10)):
                return frame,None
    mask=tuple(110<=i<110+count for i in range(ACTION_COUNT))
    if any(t and not allowed for t,allowed in zip(frame.supported_actions,mask)):
        return frame,None
    if frame.policy_mask is not None and tuple(frame.policy_mask)!=mask:
        return frame,None
    matches=mask==tuple(frame.supported_actions)
    gaps=tuple(g for g in frame.action_gaps if g!=EXISTING_GAP)
    if not matches:
        gaps+=('real_neow_choice_has_no_supported_transition',)
    return replace(frame,policy_mask=mask if matches else None,action_gaps=gaps),Proof(mask,matches,phase)


class CompactPolicySession:
    """Outer, non-mutating projection. Explicit real legality and the certified executable subset stay separate."""
    def __init__(self,delegate=None):
        if delegate is None:
            from experiments.compact_frontier193 import CompactPolicySession as Previous
            delegate=Previous()
        self.delegate=delegate
        self._lock=RLock()
        self._current=self._proof=None

    def _set(self,frame,phase=None):
        self._current,self._proof=project(frame,phase)
        return self._current

    def real_action_mask(self,*,frame_id):
        with self._lock:
            if self._current is None or frame_id!=self._current.frame_id:
                raise StaleFrameError('Requested Neow legality for a stale frame')
            return self._proof.game_legal_mask if self._proof is not None else None

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            self._current=self._proof=None
            current=self.delegate.reset(seed,ascension=ascension,final_act=final_act)
            return self._set(current,TALK if ascension==20 and final_act is True else None)

    def reset_fixture(self,request):
        with self._lock:
            self._current=self._proof=None
            return self._set(self.delegate.reset_fixture(request))

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            old=self._current
            if old is None or old.frame_id!=frame_id:
                raise StaleFrameError('Use the latest Neow policy frame')
            if action_version!=POLICY_VERSION:
                raise InterfaceMismatch('Expected current A193 version')
            if (isinstance(action_id,bool) or not isinstance(action_id,Integral) or not 0<=action_id<ACTION_COUNT
                    or not old.supported_actions[action_id]):
                raise UnverifiedSemanticsError('No verified transition for the requested A193 action')
            offers=self._proof is not None and self._proof.phase==TALK and action_id==choice_action(0)
            self._current=self._proof=None
            return self._set(self.delegate.step(action_id,frame_id=frame_id,action_version=action_version),OFFERS if offers else None)
