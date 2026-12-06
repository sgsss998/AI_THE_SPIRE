"""Expose ordinary Singing Bowl rewards and verify Fruit Juice use on either visible reward screen."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Frame, Unsupported, require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...combat_rewards import session as monster
from ...special_loot import session as loot
from ...event_results.session import relic_id,relics
from ...advanced_choices import rewards
from ...shop_range import session as potions
from ...reward_family.ordinary_belt import unchanged_rewards
from ...ordinary_pairs.reward_inventory.session import GAPS

INERT={relic_id(k) for k in ('RING_OF_THE_SNAKE','NEOWS_LAMENT','CURSED_KEY','NLOTHS_HUNGRY_FACE')}
def supported_inventory(values):
    held={r for r,_ in relics(values)}
    return (loot.BOWL in held and held <= INERT | {loot.BOWL} and
            all(w in (0,potions.FRUIT) for w in values[17:17+int(values[16])]))
settled=bind(monster.ended,inventory=supported_inventory)

class OrdinaryBowl(loot.SpecialLoot):
    def _publish(self):
        super()._publish()
        v=self.p.base
        pairs={(b.policy_id,b.simulator_id) for b in self.core._current.action_bindings}
        for j,wire in enumerate(v[17:17+int(v[16])]):
            a,eid=70+j,50+5*j
            if wire!=potions.FRUIT or (a,eid) not in pairs or not self.p.mask146[eid]:continue
            clone=self.provider.backend._env.clone()
            if not clone.is_valid(eid) or not clone.step(eid):continue
            observed=tuple(clone.observe())
            if potions.drank(v,observed,j) and unchanged_rewards(v,observed,j):
                self.choices[a]=('fruit',j)
                self._actions[a]=('fruit',eid)
        v=self.view.policy
        self.view=Frame(self.token,replace(v,mask189=tuple(i in self._actions for i in range(189)),
                                         unknown_actions=tuple(i for i in v.unknown_actions if i not in self._actions)))

    def step(self,a,*,token):
        op,slot=self.choices.get(a,(None,None))
        if op!='fruit':return super().step(a,token=token)
        require(self.active and token==self.token and self.provider.peek()==self.p,'Expired bowl reward')
        before=self.p
        self.active=False
        raw=self.core._current
        self.core.step(a,frame_id=raw.frame_id,action_version=raw.action_version)
        self.p=self.provider.peek()
        require(self.p.step_count==before.step_count+1 and potions.drank(before.base,self.p.base,slot) and
                unchanged_rewards(before.base,self.p.base,slot) and self._read()==self.rows,'Unexpected Fruit Juice result')
        self.active=True
        self._publish()
        return self.view

def install(engine):
    setup=engine._inner.delegate
    capture=setup._capture
    def opened(source):
        before=setup._prior
        f=capture(source)
        if source.done or not supported_inventory(source.state.vector):return f
        existing=setup._reward
        if f.page=='REWARD_UNVERIFIED' and existing is None and settled(before,source):
            try:current=OrdinaryBowl(setup._provider,setup._delegate)
            except Unsupported:return f
        elif f.page in ('CARD_REWARD','COMBAT_REWARD') and type(existing) is loot.SpecialLoot and existing.active:
            if existing.p!=existing.provider.peek() or existing.p.step_count!=f.engine_steps:return f
            current=object.__new__(OrdinaryBowl)
            current.__dict__.update(vars(existing))
            if current._read()!=current.rows:return f
            current._publish()
        else:return f
        setup._reward=current
        return capture(source)
    setup._capture=opened
    return engine

def project(frame,engine):
    owner=engine._inner.delegate._reward
    if type(owner) is not OrdinaryBowl or frame.page not in ('CARD_REWARD','COMBAT_REWARD') or set(frame.action_gaps)-GAPS:return frame
    v=frame.state.vector
    physical=rewards.vouchers(frame,owner)
    offered=[v[j:j+6] for j in range(322,706,6) if v[j] and not v[j+4]]
    if physical!=offered or not supported_inventory(v):return frame
    rights={110+i for i in range(len(offered))}|{177 if frame.page=='CARD_REWARD' else 171}
    for j,wire in enumerate(v[17:17+int(v[16])]):
        if wire==potions.FRUIT:rights.update((70+j,105+j))
    if owner.frame().policy.unknown_actions or rights!=set(owner._actions) or rights!={i for i,b in enumerate(frame.supported_actions) if b}:return frame
    return replace(frame,action_gaps=(),policy_mask=frame.supported_actions)
