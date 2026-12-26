"""Full A193 action masks only for a paid three-card decision and its single Neow Leave."""
from dataclasses import replace
from threading import RLock
from silent_env.action193 import ACTION_COUNT,POLICY_VERSION
from silent_env.runtime import StaleFrameError
from .session import costs,RING

GAP='native_neow_card_optional_inputs_unverified'

def game_mask(f,kind,money,deck):
    if f.done or f.action_version!=POLICY_VERSION or len(f.supported_actions)!=ACTION_COUNT:return None
    v=f.state.vector
    if (len(v)!=3118 or v[:6]!=(*money,0,1,20) or v[16:22]!=(2,0,0,0,0,0) or
            v[23]!=1 or v[32:112]!=(RING,0)+(0,)*78 or v[22]!=len(deck)//2 or v[706:898]!=deck+(0,)*(192-len(deck))
            or v[1761:1764]!=(2,1,v[22])):return None
    if kind=='offer' and f.page=='NEOW_CARD_OFFER' and v[6:10]==(10,0,10,0) and v[1769]==3 and v[2968:2970]==(1,0):
        rows=[v[i:i+6] for i in (322,328,334)]
        if (len({r[1] for r in rows})!=3 or any(r!=(1,r[1],0,0,0,1) or r[1]<=0 for r in rows) or any(v[340:706])):return None
        actions=(110,111,112,177)
    elif (kind=='leave' and f.page=='NEOW_CARD_LEAVE' and v[6:10]==(1,0,10,6) and v[1769]==1 and
            v[2968:2970]==(2,1) and v[322:706]==(8,0,0,0,0,1)+(0,)*378):
        actions=(110,)
    else:return None
    mask=tuple(i in actions for i in range(ACTION_COUNT))
    if any(a and not b for a,b in zip(f.supported_actions,mask)) or (f.policy_mask is not None and f.policy_mask!=mask):return None
    return mask

class PaidCardsMaskSession:
    def __init__(self,delegate):
        self.delegate=delegate;self._lock=RLock();self._clear()
    def _clear(self):
        self._frame=self._proof=self._money=self._deck=None
        self._normal=False
    def __getattr__(self,name):return getattr(self.delegate,name)
    def reset(self,seed,**kw):
        with self._lock:
            self._clear();self._frame=self.delegate.reset(seed,**kw)
            self._normal=kw.get('ascension',20)==20 and kw.get('final_act',True) is True
            return self._frame
    def reset_fixture(self,request):
        with self._lock:
            self._clear();self._frame=self.delegate.reset_fixture(request);return self._frame
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            old=self._frame
            if old is None or old.frame_id!=frame_id:raise StaleFrameError('Expected the current paid-card frame')
            origin=costs(old,action_id) if self._normal else None
            f=self.delegate.step(action_id,frame_id=frame_id,action_version=action_version)
            money=deck=phase=None
            if origin and f.page=='NEOW_CARD_OFFER':
                phase='offer';money=origin[1];deck=old.state.vector[706:732]
            elif self._proof is not None and old.page=='NEOW_CARD_OFFER' and f.page=='NEOW_CARD_LEAVE' and action_id in (110,111,112,177):
                phase='leave';money=self._money;deck=self._deck
                if action_id!=177:
                    i=322+6*(action_id-110);deck=deck+old.state.vector[i+1:i+3]
            self._proof=None
            if phase is not None:
                self._proof=game_mask(f,phase,money,deck)
            if self._proof is not None:
                self._money=money;self._deck=deck
                complete=self._proof==f.supported_actions
                gaps=tuple(g for g in f.action_gaps if g!=GAP)
                if not complete:gaps+=('real_paid_card_action_unimplemented',)
                f=replace(f,policy_mask=self._proof if complete else None,action_gaps=gaps)
            self._frame=f
            return f
    def real_action_mask(self,*,frame_id):
        with self._lock:
            if self._frame is None or frame_id!=self._frame.frame_id:raise StaleFrameError('Stale paid-card mask')
            if self._proof is not None:return self._proof
            upstream=getattr(self.delegate,'real_action_mask',None)
            return upstream(frame_id=frame_id) if upstream else None
