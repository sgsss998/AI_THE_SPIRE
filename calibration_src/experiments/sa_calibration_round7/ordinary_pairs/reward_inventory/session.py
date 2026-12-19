"""Settle physical belt changes without leaving the visible reward page or losing pending rewards."""
from dataclasses import replace

from experiments.reward_sources193.session import LooterUI
from experiments.reward_ui_adapter.adapter import Frame, Unsupported, require

from ...advanced_choices import rewards as menu
from ...late_shops.gifts.session import Cauldron
from ...linked_loot.purse import LooterLoot
from ...reward_family import ordinary_belt as ordinary, session as family
from ...shop_range import session as bottles

GAPS = {'native_reward_legal_oracle_partial', 'inventory_or_claim_actions_unverified',
        'real_reward_inventory_actions_lack_verified_transitions'}


class MerchantBelt(Cauldron):
    def _publish(self):
        super()._publish()
        if self.bundle is not None:
            return
        before = self.p.base
        held = set(dict(bottles.relics(before)))
        if bottles.HEAL_MODS.intersection(held):
            return
        actual = {(b.policy_id,b.simulator_id) for b in self.core._current.action_bindings}
        for slot, wire in enumerate(before[17:17+int(before[16])]):
            aid, eid = 70 + slot, 50 + 5*slot
            if wire != bottles.FRUIT or (aid,eid) not in actual or not self.p.mask146[eid]:
                continue
            clone = self.provider.backend._env.clone()
            if not clone.is_valid(eid) or not clone.step(eid):
                continue
            after = tuple(clone.observe())
            if bottles.drank(before,after,slot) and ordinary.unchanged_rewards(before,after,slot):
                self.choices[aid] = ('fruit',slot)
                self._actions[aid] = ('fruit',eid)
        policy = self.view.policy
        self.view = Frame(self.token, replace(policy,mask189=tuple(i in self._actions for i in range(189)),
                                unknown_actions=tuple(i for i in policy.unknown_actions if i not in self._actions)))

    def step(self, aid, *, token):
        if self.choices.get(aid, (None,))[0] != 'fruit':
            return super().step(aid,token=token)
        require(self.active and self.p==self.provider.peek() and token==self.token,'Expired Cauldron bottle')
        _,slot = self.choices[aid]
        prior = self.p
        self.active=False
        src=self.core._current
        self.core.step(aid,frame_id=src.frame_id,action_version=src.action_version)
        self.p=self.provider.peek()
        before,after=prior.base,self.p.base
        require(self.p.step_count==prior.step_count+1 and bottles.drank(before,after,slot)
                and ordinary.unchanged_rewards(before,after,slot),'Fruit Juice changed unclaimed merchant rewards')
        rows=self._read()
        require([r[:5] for r in self.rows]==[r[:5] for r in rows],'Merchant bottles changed identity or order')
        self.rows=rows;self.active=True;self._publish()
        return self.frame()


def install(engine):
    if getattr(engine,'_has_reward_belt_bindings',False):
        return engine
    setup = engine._inner.delegate
    capture = setup._capture

    def project_capture(source):
        frame = capture(source)
        old = setup._reward
        if frame.page!='COMBAT_REWARD':
            return frame
        if type(old) is family.RewardDiscard and any(p in bottles.OUTSIDE for p in source.state.vector[17:22]):
            setup._reward = ordinary.OrdinaryBelt(old,setup._provider)
        elif type(old) is LooterUI and old.follow is None and old.before==setup._provider.peek():
            first=old.initial.policy.base1761[322:328]
            if first[0]!=4 or first[2:]!=(1,0,0,1):
                return frame
            try: holder=LooterLoot(setup._provider,setup._delegate,first[1])
            except Unsupported:return frame
            setup._reward=holder
        elif type(old) is Cauldron and (bottles.FRUIT in source.state.vector[17:22] or
                set(dict(bottles.relics(source.state.vector)))=={bottles.relic_id('RING_OF_THE_SNAKE'),bottles.relic_id('CAULDRON')}):
            obj=MerchantBelt.__new__(MerchantBelt)
            obj.__dict__.update(vars(old))
            obj._publish()
            setup._reward=obj
        else:
            return frame
        return capture(source)

    setup._capture=project_capture
    engine._has_reward_belt_bindings = True
    return engine


def project(frame,engine):
    owner=engine._inner.delegate._reward
    if frame.page not in ('COMBAT_REWARD','CARD_REWARD') or set(frame.action_gaps)-GAPS:
        return frame
    if isinstance(owner,ordinary.OrdinaryBelt):
        return ordinary.project(frame,engine)
    if type(owner) not in (MerchantBelt,LooterLoot) or not owner.active or owner.provider.peek()!=owner.p or owner.p.step_count!=frame.engine_steps:
        return frame
    v=frame.state.vector
    shown=[v[j:j+6] for j in range(322,706,6) if v[j] and not v[j+4]]
    if type(owner) is MerchantBelt:
        rows=owner._read()
        want=[(*r[:5],1) for r in rows if r[0]==3]
        back=176
    else:
        want=menu.vouchers(frame,owner)
        back=177 if frame.page=='CARD_REWARD' else 171
    if want!=shown:return frame
    rights={back}|{110+i for i in range(len(shown))}
    for j,p in enumerate(v[17:17+int(v[16])]):
        if p:
            if p not in bottles.POTION_IDS:return frame
            rights.add(105+j)
            if p in bottles.OUTSIDE:rights.add(70+j)
    if rights!=set(owner._actions) or rights!={a for a,bit in enumerate(frame.supported_actions) if bit} or owner.frame().policy.unknown_actions:
        return frame
    if type(owner) is MerchantBelt and not getattr(engine,'_has_reversible_cauldron',False):
        return replace(frame,policy_mask=None,action_gaps=('cauldron_map_and_reward_return_unverified',))
    return replace(frame,policy_mask=frame.supported_actions,action_gaps=())
