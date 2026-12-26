"""Publish known zero turn counters only on a witnessed ordinary map-to-opening-hand transition."""
from dataclasses import replace
from threading import RLock

from experiments.public_hand_fees.session import SUFFIX
from silent_env.action193 import POLICY_VERSION, choice_slot
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from .map_count import MapCountSession, opening_columns

VERSION = '+first-fight-public-turn-counters-v1'
STARTER = tuple(c for card in (16,*([320]*5),*([103]*5),326,230) for c in (card,0))
LAYOUTS = {((101,0),): (4,5,(54,3)), ((126,0),(117,3)): (3,7,(15,))}


def witnessed(old, action, new):
    if old is None or old.action_version!=POLICY_VERSION or new.action_version!=POLICY_VERSION:
        return False
    cols=opening_columns(old)
    if cols is None:
        return False
    slot=choice_slot(action)
    if slot is None or slot>=len(cols):
        return False
    a,b=old.state.vector,new.state.vector
    if (len(b)!=3118 or new.page!='DELEGATED' or new.done or new.engine_steps!=old.engine_steps+1
            or b[3:10]!=(1,1,20,9,1,5,0) or b[10:12]!=(cols[slot],0)
            or a[:3]!=b[:3] or a[16:24]!=b[16:24] or b[16:22]!=(2,0,0,0,0,0)
            or b[706:898]!=a[706:898] or b[706:898]!=STARTER+(0,)*(192-len(STARTER))):
        return False
    before=tuple(a[k:k+2] for k in range(32,112,2) if a[k])
    after=tuple(b[k:k+2] for k in range(32,112,2) if b[k])
    if after not in LAYOUTS or (after==((101,0),) and before!=after) or (len(after)==2 and before!=((126,0),(117,4))):
        return False
    energy,hand,enemies=LAYOUTS[after]
    actual=tuple(int(b[k]) for k in range(993,1253,52) if b[k])
    if (actual!=enemies or b[898:906]!=(b[0],b[1],0,energy,0,hand,13-hand,1)
            or b[1761:1774]!=(2,len(after),13,hand,13-hand,0,0,0,0,len(enemies),2,0,0)):
        return False
    if b[2765:2770] not in ((0,0,0,0,0),(2,0,0,0,0)):
        raise InterfaceMismatch('First-turn counts conflict with the witnessed untouched hand')
    return True


class InitialTurnCountsSession:
    def __init__(self,delegate=None):
        self.delegate=MapCountSession() if delegate is None else delegate
        self._lock=RLock()
        self._frame=None
        self._normal=False

    def _publish(self,frame,prior=None,action=None):
        self._frame=None
        version=frame.state.state_version
        if VERSION in version or not version.endswith(SUFFIX):
            raise InterfaceMismatch('Unrecognized first-fight state version')
        v=frame.state.vector
        if self._normal and witnessed(prior,action,frame):
            v=v[:2765]+(2,0,0,0,0)+v[2770:]
        self._frame=replace(frame,state=replace(frame.state,vector=v,state_version=version.removesuffix(SUFFIX)+VERSION+SUFFIX))
        return self._frame

    def reset(self,seed,*,ascension=20,final_act=True):
        with self._lock:
            self._frame=None
            self._normal=ascension==20 and final_act is True
            return self._publish(self.delegate.reset(seed,ascension=ascension,final_act=final_act))

    def reset_fixture(self,request):
        with self._lock:
            self._frame=None
            self._normal=False
            return self._publish(self.delegate.reset_fixture(request))

    def _check(self,frame_id):
        if self._frame is None or frame_id!=self._frame.frame_id:
            raise StaleFrameError('Expected latest first-turn frame')

    def route_columns(self,*,frame_id):
        with self._lock:
            self._check(frame_id)
            read=getattr(self.delegate,'route_columns',None)
            return read(frame_id=frame_id) if read else None

    def real_action_mask(self,*,frame_id):
        with self._lock:
            self._check(frame_id)
            read=getattr(self.delegate,'real_action_mask',None)
            return read(frame_id=frame_id) if read else None

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            self._check(frame_id)
            old=self._frame
            return self._publish(self.delegate.step(action_id,frame_id=frame_id,action_version=action_version),old,action_id)
