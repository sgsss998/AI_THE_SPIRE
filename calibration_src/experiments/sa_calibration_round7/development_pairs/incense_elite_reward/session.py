"""Bind a physically present Incense Burner drop to the same elite claim and card-identity receipts."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...elite_claims import session as rule
from ...ordinary_pairs.reward_inventory.session import GAPS
from ..bowl_doll_followups.source import POTIONS

BURNER=rule.game.relic_id('INCENSE_BURNER')
LIQUID_MEMORIES=next(code for code,name in POTIONS.items() if name=='LiquidMemories')
class IncenseElite(rule.Elite):
    _physical=bind(rule.base.EliteLoot._read,DROPS={BURNER})
    step=bind(rule.Elite.step,COUNTERS={**rule.COUNTERS,BURNER:1})

def install(engine):
    controller=engine._inner.delegate
    if getattr(controller,'_burner_drops',False):return engine
    previous=controller._capture
    def capture(source):
        old=controller._prior
        frame=previous(source)
        if old is None or frame.page!='REWARD_UNVERIFIED' or controller._reward is not None or old.engine_steps+1!=source.engine_steps:
            return frame
        before,after=old.state.vector,source.state.vector
        if (before[5:10]!=(20,9,1,4,0) or after[5:10]!=(20,2,0,4,0) or after[0]<=0
            or before[3:6]!=after[3:6] or rule.game.deck(before)!=rule.game.deck(after)
            or [k for k,n in rule.game.relics(before)]!=[k for k,n in rule.game.relics(after)]):
            return frame
        try:new=IncenseElite(controller._provider,controller._delegate)
        except Unsupported:return frame
        controller._reward=new
        return previous(source)
    controller._capture=capture
    controller._burner_drops=True
    return engine

def project(frame,engine):
    if frame.page not in ('COMBAT_REWARD','CARD_REWARD') or not frame.action_gaps or set(frame.action_gaps)-GAPS:return frame
    owner=engine._inner.delegate._reward
    if type(owner) is not IncenseElite or not owner.active or owner.provider.peek()!=owner.p or owner.p.step_count!=frame.engine_steps:return frame
    v=owner.p.base;buttons={a for a,on in enumerate(frame.supported_actions) if on}
    if owner.frame().policy.unknown_actions or buttons!=set(owner._actions) or owner._read()!=owner.rows:return frame
    if set(v[17:17+int(v[16])])-{0,LIQUID_MEMORIES}:return frame
    if {105+i for i,val in enumerate(v[17:17+int(v[16])]) if val}!={a for a in buttons if 105<=a<110}:return frame
    if any(70<=a<105 for a in buttons):return frame
    return replace(frame,policy_mask=frame.supported_actions,action_gaps=())

