"""Keep real belt actions on event loot and independently check existing single-bundle and chest menus."""
from dataclasses import replace
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...combat_rewards.potion_click import PotionRewardControls,public_mask
from ...combat_rewards.mushroom_reward import MushroomReward,FUNGI
from ...event_rewards import session as events
from ...reward_family.ordinary_belt import OrdinaryBelt,unchanged_rewards
from ...special_loot.smoke import EmptySmokeLoot
from ...boss_victory.session import BossReward
from ...bottled_treasure import session as bottled
from ...advanced_choices import rewards as known
from ..encounters import chests
from ..extra import session as extra

class EventBelt(PotionRewardControls):
    _drink=staticmethod(OrdinaryBelt._drink)
    _supplement=OrdinaryBelt._supplement
    def step(self,a,*,token):
        prior=self.reward.frame()
        require(token==(self.epoch,prior.token) and self.reward.active,'Expired event potion')
        op=self._supplement(prior.policy).get(a)
        if op is None or op[0]!='drink':return super().step(a,token=token)
        before=self.provider.peek()
        require(before==self.reward.packet,'Different event potion owner')
        env=self.provider.backend._env;slot=a-70;v=before.base
        initial=known.belt.effects.reader().streams(env)[0] if v[17+slot]==known.belt.effects.BREW else None
        self.epoch=uuid4().hex;self.reward.active=False
        f=self.core._current;self.core.step(a,frame_id=f.frame_id,action_version=f.action_version)
        after=self.provider.peek();w=after.base
        require(before.step_count+1==after.step_count and self._drink(v,w,slot,initial,env)
                and unchanged_rewards(v,w,slot),'Drinking altered unrelated event rewards')
        old=self.reward.rows;new=events.rows(self.provider,after)
        require([x[:2] for x in old]==[x[:2] for x in new],'Reward identity changed while drinking')
        self.reward.packet=after;self.reward.rows=new;self.reward.active=True;self.reward._publish()
        return self.frame()

def later_event(before,after,transition):
    if not before or not transition or before.engine_steps+1!=after.engine_steps:return None
    v,w=before.state.vector,after.state.vector
    if (v[4] not in (2,3) or v[5:9]!=(20,1,0,3) or v[9] not in (events.LAB,events.WOMAN)
            or w[5:10]!=(20,2,0,3,0) or v[3:6]!=w[3:6] or v[10:112]!=w[10:112]
            or events.events.deck(w)!=events.events.deck(v)):return None
    j=transition[1]-81
    if v[9]==events.LAB and j==0:n,price=2,0
    elif v[9]==events.WOMAN and j in (0,1,2):n,price=j+1,(20,30,40)[j]
    else:return None
    return (events.POTION,n) if v[2]>=price and w[:3]==(v[0],v[1],v[2]-price) else None

def install(engine):
    owner=engine._inner.delegate;old_capture=owner._capture
    def capture(source):
        old=owner._prior;transition=owner._transition
        f=old_capture(source);reward=owner._reward
        if f.page=='REWARD_UNVERIFIED' and reward is None:
            n=later_event(old,source,transition)
            if n:
                try:owner._reward=EventBelt(events.EventRewards(owner._provider,owner._delegate,n),owner._delegate)
                except Unsupported:return f
                return old_capture(source)
        if f.page not in ('COMBAT_REWARD','CARD_REWARD'):return f
        try:
            if type(reward) is PotionRewardControls and reward.event:
                new=EventBelt(reward.reward,owner._delegate)
            elif type(reward) is MushroomReward and old and old.engine_steps+1==source.engine_steps:
                v=old.state.vector
                if v[4:10]!=(1,20,9,1,3,0) or [v[j] for j in range(993,1253,52) if v[j]]!=[FUNGI]*3:return f
                new=extra.Mushroom(owner._provider,owner._delegate)
            elif old and chests.base.opened(old,source):
                if isinstance(reward,(chests.Chest,bottled.Bottle)):return f
                items=chests.physical(owner._provider,owner._provider.peek())
                if any(k==2 and val in bottled.IDS for k,val in items):
                    new=bottled.Bottle(owner._provider,owner._delegate)
                    if not any(op=='open' for op,eid in new._actions.values()):return f
                else:
                    new=chests.Chest(owner._provider,owner._delegate,0)
                    if not any(op=='relic' for op,eid in new._actions.values()):return f
            else:return f
        except Unsupported:return f
        owner._reward=new
        return old_capture(source)
    owner._capture=capture;return engine

boss=_local_dependencies(known.project,SOURCES=known.SOURCES+(BossReward,EmptySmokeLoot))
def project(f,e):
    f=extra.project(boss(f,e),e)
    owner=e._inner.delegate._reward
    if not isinstance(owner,EventBelt) or f.page!='COMBAT_REWARD':return f
    p=owner.provider.peek()
    if f.engine_steps!=p.step_count or owner.reward.packet!=p or events.rows(owner.provider,p)!=owner.reward.rows:return f
    return public_mask(f,e)
