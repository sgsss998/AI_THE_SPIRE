"""Expose a verified out-of-combat Entropic Brew on a physical four-card reward bundle."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Frame,Unsupported,require
from ...reward_family.card_bundles import CardBundle,QUESTION
from ...reward_family.ordinary_belt import unchanged_rewards
from ...shop_range.followup import effects
from ...shop_range.session import OUTSIDE,POTION_IDS,relics
from ...special_loot.session import card_groups

GAPS={'native_reward_legal_oracle_partial','inventory_or_claim_actions_unverified'}

def four_cards(owner):
    if not owner.active or owner.p!=owner.provider.peek() or owner.p.step_count!=owner.core._current.engine_steps:
        return False
    rows=owner._read()
    return (rows==owner.rows and QUESTION in dict(relics(owner.p.base)) and card_groups(rows)==[0]
            and len(rows)==5 and [x[0] for x in rows]==[1,1,1,1,6] and all(x[-1] for x in rows))

class BundleBelt(CardBundle):
    def brew_slot(self,slot):
        before=self.p.base
        if before[17+slot]!=effects.BREW or not four_cards(self):return False
        actual={(b.policy_id,b.simulator_id) for b in self.core._current.action_bindings}
        wire=50+5*slot;env=self.provider.backend._env
        if (70+slot,wire) not in actual or not self.p.mask146[wire] or not env.is_valid(wire):return False
        trial=env.clone();initial=effects.reader().streams(env)[0]
        if not trial.step(wire):return False
        after=tuple(trial.observe())
        return (effects.check_brew(before,after,slot,initial,effects.reader().streams(trial)[0])
                and unchanged_rewards(before,after,slot))

    def _publish(self):
        super()._publish()
        rights={}
        for slot in range(int(self.p.base[16])):
            if self.brew_slot(slot):
                rights[70+slot]=('brew',slot)
        if not rights:return
        self.choices.update(rights)
        self._actions.update({a:('brew',50+5*slot) for a,(_,slot) in rights.items()})
        p=self.view.policy
        self.view=Frame(self.token,replace(p,mask189=tuple(bit or i in rights for i,bit in enumerate(p.mask189)),
                                          unknown_actions=tuple(i for i in p.unknown_actions if i not in rights)))

    def step(self,aid,*,token):
        if self.choices.get(aid,(None,))[0]!='brew':return super().step(aid,token=token)
        slot=aid-70
        require(self.active and token==self.token and self.brew_slot(slot),'Expired reward bottle')
        prior=self.p;initial=effects.reader().streams(self.provider.backend._env)[0];self.active=False
        f=self.core._current
        self.core.step(aid,frame_id=f.frame_id,action_version=f.action_version)
        self.p=self.provider.peek()
        require(self.p.step_count==prior.step_count+1 and self._read()==self.rows
                and unchanged_rewards(prior.base,self.p.base,slot)
                and effects.check_brew(prior.base,self.p.base,slot,initial,effects.reader().streams(self.provider.backend._env)[0]),
                'Drinking changed the reward, statistics, or potion random stream')
        self.active=True;self._publish()
        return self.frame()

def install(engine):
    if getattr(engine,'_four_card_bundle_belt',False):return engine
    setup=engine._inner.delegate
    previous=setup._capture
    def capture(source):
        f=previous(source);obj=setup._reward
        if type(obj) is CardBundle and f.page in ('CARD_REWARD','COMBAT_REWARD') and effects.BREW in f.state.vector[17:22]:
            try:matched=four_cards(obj)
            except Unsupported:matched=False
            if matched:
                new=BundleBelt.__new__(BundleBelt)
                new.__dict__.update(vars(obj));new._publish();setup._reward=new
                return previous(source)
        return f
    setup._capture=capture;engine._four_card_bundle_belt=True
    return engine

def project(f,engine):
    obj=engine._inner.delegate._reward
    if type(obj) is not BundleBelt or f.page not in ('CARD_REWARD','COMBAT_REWARD') or set(f.action_gaps)-GAPS:return f
    if not obj.active or obj.p.step_count!=f.engine_steps or obj.frame().policy.unknown_actions:return f
    try:matched=four_cards(obj)
    except Unsupported:return f
    empty_after_claim=(obj.bundle is None and not obj.memory and obj.p==obj.provider.peek() and obj.rows==obj._read()
                       and obj.rows==[(6,0,0,0,0,1)] and obj.p.step_count==obj.core._current.engine_steps)
    if not matched and not empty_after_claim:return f
    v=f.state.vector
    if v[17:22]!=obj.p.base[17:22]:return f
    rights={171} if empty_after_claim else {110,171} if obj.bundle is None else {110,111,112,113,177}
    if (f.page=='COMBAT_REWARD')!=(obj.bundle is None):return f
    for j,item in enumerate(v[17:17+int(v[16])]):
        if not item:continue
        if item not in POTION_IDS:return f
        rights.add(105+j)
        if item in OUTSIDE:rights.add(70+j)
    if rights!=set(obj._actions) or rights!={i for i,bit in enumerate(f.supported_actions) if bit}:return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
