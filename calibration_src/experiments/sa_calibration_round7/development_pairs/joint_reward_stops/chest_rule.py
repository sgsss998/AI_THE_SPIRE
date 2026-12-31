"""Recover the final Matryoshka charge using the chest transition and physical reward rows."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...development_rewards.encounters import chests
from ...event_results.session import deck,relic_id,relics
from ...ordinary_pairs.reward_inventory.session import GAPS

PASSIVE=frozenset(relic_id(n) for n in ('BRONZE_SCALES','MOLTEN_EGG','MEAL_TICKET','SHURIKEN'))

def last_charge(before,after):
    if before is None or before.done or after.done:return False
    v,w=before.state.vector,after.state.vector
    old=dict(relics(v));new=dict(relics(w))
    if old.get(chests.DOLL)!=2 or new.get(chests.DOLL)!=0:return False
    match=[i for i in range(32,112,2) if v[i]==chests.DOLL]
    if len(match)!=1:return False
    normalized=list(v)
    normalized[match[0]+1]=0
    return chests.base.opened(replace(before,state=replace(before.state,vector=tuple(normalized))),after)

def receipt(before,after,operation,item,rng,end):
    if operation!='relic' or item not in PASSIVE:
        return chests.receipt(before,after,operation,item,rng,end)
    held=relics(before)
    if len(held)>=40 or item in dict(held):return False
    return (before[:6]==after[:6] and before[10:23]==after[10:23] and after[23]==before[23]+1
            and before[24:26]==after[24:26] and relics(after)==held+((item,0),)
            and deck(before)==deck(after) and end==rng)

class FinalCharge(chests.Chest):
    _publish=bind(chests.Chest._publish,receipt=receipt)
    step=bind(chests.Chest.step,receipt=receipt)

def install(engine):
    controller=engine._inner.delegate
    if getattr(controller,'_final_charge_receipt',False):return engine
    original=controller._capture
    def capture(source):
        old=controller._prior
        frame=original(source)
        if frame.page!='REWARD_UNVERIFIED' or controller._reward is not None or not last_charge(old,source):
            return frame
        try:new=FinalCharge(controller._provider,controller._delegate,1)
        except Unsupported:return frame
        controller._reward=new
        return original(source)
    controller._capture=capture
    controller._final_charge_receipt=True
    return engine

def project(frame,engine):
    if frame.page!='COMBAT_REWARD' or not frame.action_gaps or set(frame.action_gaps)-GAPS:return frame
    owner=engine._inner.delegate._reward
    if type(owner) is not FinalCharge or not owner.active or owner.provider.peek()!=owner.p or owner.p.step_count!=frame.engine_steps:
        return frame
    if owner.frame().policy.unknown_actions or chests.physical(owner.provider,owner.p)!=owner.rows:return frame
    v=owner.p.base
    actions={i for i,x in enumerate(frame.supported_actions) if x}
    discard={105+i for i,w in enumerate(v[17:17+int(v[16])]) if w}
    raw={i for i,x in enumerate(engine._raw.backend_mask) if x}
    if raw!={*range(81,81+len(owner.rows)),*(75+a-105 for a in discard)}:return frame
    expected={**{171 if k==6 else 110+i:({2:'relic',4:'gold',5:'key',6:'leave'}[k],81+i) for i,(k,val) in enumerate(owner.rows)},
        **{a:('discard',75+a-105) for a in discard}}
    visible=[(k,val,owner.linked if k==5 else 0,0,0,1) for k,val in owner.rows if k!=6]
    encoded=[frame.state.vector[k:k+6] for k in range(322,706,6) if frame.state.vector[k]]
    if encoded!=visible or owner._actions!=expected or actions!=set(expected):return frame
    return replace(frame,policy_mask=frame.supported_actions,action_gaps=())
