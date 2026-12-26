"""Allow original Wheel relic pickups only when a real primitive produces the expected inventory."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...event_rewards import session as wheel
from ...development_rewards.late_gaps.menus import EventBelt
from ...ordinary_pairs.reward_inventory.session import GAPS
from ...shop_range.followup import effects

BELT=wheel.events.relic_id('POTION_BELT')
COUNTERS={BELT:0,wheel.events.relic_id('INK_BOTTLE'):1,wheel.events.relic_id('TOXIC_EGG'):0}
ALLOWED=wheel.IMMEDIATE|COUNTERS

def acquired(before,after,item):
    if (item not in COUNTERS or item in dict(wheel.events.relics(before)) or before[23]>=40
            or before[3:10]!=after[3:10] or before[4:9]!=(1,20,2,0,3)
            or (item==BELT and before[16]>3)):
        return False
    expected=list(before[:112])
    expected[23]+=1
    j=32+2*int(before[23]);expected[j:j+2]=item,COUNTERS[item]
    if item==BELT:expected[16]+=2
    return tuple(expected)==after[:112] and wheel.events.deck(before)==wheel.events.deck(after)

class Prize(wheel.EventRewards):
    _publish=bind(wheel.EventRewards._publish,IMMEDIATE=ALLOWED)
    def step(self,action,*,token):
        if action!=110 or self._actions.get(action,())[0:1]!=('relic',):
            return super().step(action,token=token)
        require(self.active and self.token==token and self.provider.peek()==self.packet,'Expired Wheel prize')
        before=self.packet;item=self.rows[0][1]
        env=self.provider.backend._env
        words=effects.reader().streams(env)
        self.active=False
        after=self.provider.step(self._actions[action][1])
        rows=wheel.rows(self.provider,after)
        require(after.step_count==before.step_count+1 and acquired(before.base,after.base,item)
                and effects.reader().streams(env)==words and rows==self.rows[1:],
                'Wheel claim changed unrelated resources, rewards, or random streams')
        self.packet,self.rows,self.active=after,rows,True
        self._publish()
        return self.frame()

def install(engine):
    if getattr(engine,'_checked_wheel_initial_items',False):
        return engine
    owner=engine._inner.delegate
    previous=owner._capture
    def capture(source):
        f=previous(source)
        old=owner._reward
        if f.page!='COMBAT_REWARD' or type(old) is not EventBelt or type(old.reward) is not wheel.EventRewards:
            return f
        trans=owner._transition
        rows=old.reward.rows
        if (not trans or wheel.entry(owner._prior,source,trans[1])!=(wheel.RELIC,1)
                or owner._prior.state.vector[9]!=wheel.WHEEL or any(f.state.vector[17:22])
                or len(rows)!=2 or rows[0][0]!=wheel.RELIC or not rows[0][2]
                or rows[0][1] not in COUNTERS or 110 in old.reward._actions):
            return f
        item=rows[0][1];env=engine._source._env
        if not env.is_valid(81):return f
        trial=env.clone();p=old.provider.peek()
        if (not trial.step(81) or not acquired(p.base,tuple(trial.observe()),item)
                or effects.reader().streams(trial)!=effects.reader().streams(env)):
            return f
        try:
            replacement=Prize(old.provider,old.core,(wheel.RELIC,1))
        except Unsupported:
            return f
        if set(replacement._actions)!={110,171}:return f
        owner._reward=EventBelt(replacement,old.core)
        return previous(source)
    owner._capture=capture
    engine._checked_wheel_initial_items=True
    return engine

def project(f,e):
    if f.page!='COMBAT_REWARD' or f.done or set(f.action_gaps)-GAPS:return f
    h=e._inner.delegate._reward
    if type(h) is not EventBelt or type(h.reward) is not Prize:return f
    w=h.reward;p=h.provider.peek()
    if (w.packet!=p or p.step_count!=f.engine_steps or wheel.rows(h.provider,p)!=w.rows
            or any(p.base[17:22]) or w.frame().policy.unknown_actions):
        return f
    expected={171} if len(w.rows)==1 else {110,171}
    if expected==set(w._actions)=={i for i,b in enumerate(f.supported_actions) if b}:
        return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
