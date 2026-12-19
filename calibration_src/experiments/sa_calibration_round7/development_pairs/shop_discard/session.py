"""A full belt becoming available changes the purchasability bit, not the physical shelf."""
from numbers import Integral
from experiments.public_shop.session import check
from silent_env.policy_actions import POLICY_VERSION
from silent_env.runtime import StaleFrameError
from ...late_shops.payment import session as payment

def physical_receipt(before,after,slot):
    slots=int(before[16])
    if not 1<=slots<=5 or not 0<=slot<slots or not all(before[17:17+slots]):
        return False
    if payment.base.stock.SOZU in dict(payment.base.stock.relics(before)):
        return False
    expected=list(before[:898])
    if len(expected)!=898 or before[5:10]!=(20,8,0,1,0):
        return False
    expected[17+slot]=0
    for pos in range(10,13):
        start=322+6*pos
        kind,identity,_,price,_,enabled=before[start:start+6]
        if kind:
            if kind!=3 or not identity or price<=0 or enabled:
                return False
            expected[start+5]=int(before[2]>=price)
    return tuple(expected)==tuple(after[:898])

def install(engine):
    if getattr(engine,'_verified_full_shop_discard',False):
        return engine
    inner=engine._inner
    source=inner._core._session
    previous=inner.step
    def step(action,*,frame_id,action_version):
        with inner._lock:
            op=inner._commands.get(action) if isinstance(action,Integral) and not isinstance(action,bool) else None
            f=inner._current
            if not (isinstance(op,tuple) and op[0]==payment.DROP and f is not None and f.page=='SHOP_SCREEN'):
                return previous(action,frame_id=frame_id,action_version=action_version)
            if f.frame_id!=frame_id or inner._parent is not inner.delegate._current:
                raise StaleFrameError('Shop discard expired')
            check(action_version==POLICY_VERSION,'Shop discard action version changed')
            parent=inner._parent
            v=parent.state.vector
            slot=op[1]
            if not all(v[17:17+int(v[16])]) or payment.base.stock.SOZU in dict(payment.base.stock.relics(v)):
                return previous(action,frame_id=frame_id,action_version=action_version)
            inner.delegate._provider.peek()
            raw=source._current
            command=75+slot
            check(action==105+slot and raw.engine_steps==f.engine_steps==source._env.steps
                and raw.backend_mask[command] and raw.packet_sha256==raw.choice_metadata['packet_sha256']
                and any(b.policy_id==action and b.simulator_id==command for b in raw.bindings),'Missing physical belt slot')
            trial=source._env.clone()
            check(trial.is_valid(command) and trial.step(command),'Physical shop discard was rejected')
            prediction=tuple(trial.observe())
            if prediction[322:898]==v[322:898] or not physical_receipt(v,prediction,slot):
                return previous(action,frame_id=frame_id,action_version=action_version)
            inner._current=None
            inner._parent=inner.delegate.step(action,frame_id=parent.frame_id,action_version=parent.action_version)
            check(inner._parent.engine_steps==f.engine_steps+1 and physical_receipt(v,inner._parent.state.vector,slot),
                  'Applied shop discard differs from its physical receipt')
            return inner._shelf()
    inner.step=step
    engine._verified_full_shop_discard=True
    return engine
