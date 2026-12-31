"""Bind War Paint to its exact physical reward row, real deck slots and miscellaneous random state."""
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.treasure_reward_640.session import ChestRewards
from ...development_rewards.encounters import chests
from ...development_rewards.late_gaps.menus import EventBelt
from ...event_rewards import session as event
from ...shop_range.followup import effects as fx
from ..reward_cohort import session as prizes

def receipt(v,w,kind,item,initial,final):
    if kind=='relic' and item==fx.PAINT:
        return chests.base.receipt(v,w,kind,item,initial,final)
    return prizes.receipt(v,w,kind,item,initial,final)

class Chest(chests.Chest):
    _publish=bind(chests.Chest._publish,receipt=receipt)
    step=bind(chests.Chest.step,receipt=receipt)

class Wheel(prizes.Wheel):
    def _publish(self):
        super()._publish()
        if self.rows!=((2,fx.PAINT,True),(6,0,True)):return
        v=self.packet.base
        if fx.PAINT in dict(chests.game.relics(v)) or not 0<v[23]<40:return
        env=self.provider.backend._env
        initial=fx.reader().streams(env)[1]
        clone=env.clone()
        if clone.is_valid(81) and clone.step(81) and receipt(v,tuple(clone.observe()),'relic',fx.PAINT,initial,fx.reader().streams(clone)[1]):
            bind(event.EventRewards._publish,IMMEDIATE=event.IMMEDIATE|prizes.START|{fx.PAINT:0})(self)
    def step(self,a,*,token):
        if a!=110 or self.rows!=((2,fx.PAINT,True),(6,0,True)):
            return super().step(a,token=token)
        require(self.active and self.token==token and self.provider.peek()==self.packet and self._actions.get(a)==('relic',81),'Wrong War Paint offer')
        v=self.packet
        env=self.provider.backend._env
        initial=fx.reader().streams(env)[1]
        self.active=False
        after=self.provider.step(81)
        rows=event.rows(self.provider,after)
        require(after.step_count==v.step_count+1 and rows==((6,0,True),) and receipt(v.base,after.base,'relic',fx.PAINT,initial,fx.reader().streams(env)[1]),'Different War Paint upgrades or a different RNG advance')
        self.packet,self.rows,self.active=after,rows,True
        self._publish()
        return self.frame()

def install(engine):
    owner=engine._inner.delegate
    previous=owner._capture
    def capture(source):
        frame=previous(source)
        old=owner._reward
        if frame.page!='COMBAT_REWARD' or source.done:return frame
        try:
            if type(old) in (chests.Chest,prizes.Chest,ChestRewards):
                extra=chests.opened(owner._prior,source)
                if extra is None:return frame
                rows=chests.physical(owner._provider,owner._provider.peek())
                if (2,fx.PAINT) not in rows:return frame
                chosen=110+rows.index((2,fx.PAINT))
                if frame.supported_actions[chosen]:return frame
                new=Chest(owner._provider,owner._delegate,extra)
                if chosen not in new._actions:return frame
            elif type(old) is EventBelt and type(old.reward) is event.EventRewards:
                if old.reward.rows!=((2,fx.PAINT,True),(6,0,True)) or not owner._transition:return frame
                if event.entry(owner._prior,source,owner._transition[1])!=(2,1):return frame
                new=EventBelt(Wheel(old.provider,old.core,(2,1)),old.core)
                if 110 not in new.reward._actions:return frame
            else:return frame
        except Unsupported:return frame
        owner._reward=new
        return previous(source)
    owner._capture=capture
    return engine
