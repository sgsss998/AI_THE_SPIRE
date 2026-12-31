"""Certify the two original empty-pocket screens for a curse-paid Neow choice."""
from dataclasses import replace
from threading import RLock
from experiments.reward_resolution193.mask import game_mask,GAP
from silent_env.runtime import StaleFrameError
from .session import curse_offer

class CurseMaskSession:
    def __init__(self,delegate):
        self.delegate=delegate;self._lock=RLock()
        self._frame=self._proof=self._paid=None
    def __getattr__(self,name):return getattr(self.delegate,name)
    def reset(self,seed,**kw):
        with self._lock:
            self._proof=self._paid=None;self._frame=self.delegate.reset(seed,**kw);return self._frame
    def reset_fixture(self,request):
        with self._lock:
            self._proof=self._paid=None;self._frame=self.delegate.reset_fixture(request);return self._frame
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            prior=self._frame
            if prior is None or frame_id!=prior.frame_id:raise StaleFrameError('Stale Neow decision')
            opening=curse_offer(prior,action_id)
            f=self.delegate.step(action_id,frame_id=frame_id,action_version=action_version)
            paid=None;phase=None
            if opening and f.page=='NEOW_CARD_OFFER':
                v=f.state.vector;raw=prior.state.vector
                if v[22]==14 and v[706:732]==raw[706:732] and v[733]==0:
                    paid=v[706:734];phase='offer'
            elif (self._paid is not None and self._proof is not None and prior.page=='NEOW_CARD_OFFER'
                    and f.page=='NEOW_CARD_LEAVE' and action_id in (110,111,112,177)):
                paid=self._paid;phase='leave'
                if action_id!=177:
                    off=323+6*(action_id-110);paid+=prior.state.vector[off:off+2]
            self._proof=self._paid=None
            if phase:
                proof=game_mask(f,phase,(59,66,99),paid)
                if proof is not None and proof==f.supported_actions:
                    self._proof=proof;self._paid=paid
                    f=replace(f,policy_mask=proof,action_gaps=tuple(g for g in f.action_gaps if g!=GAP))
            self._frame=f;return f
    def real_action_mask(self,*,frame_id):
        with self._lock:
            if self._frame is None or self._frame.frame_id!=frame_id:raise StaleFrameError('Stale Neow mask')
            if self._proof is not None:return self._proof
            return self.delegate.real_action_mask(frame_id=frame_id)
