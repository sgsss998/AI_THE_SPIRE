"""The Bell's settled relic shelf and Tiny House's gold, card, potion and belt."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Frame,require
from ..event_rewards import gifts as old
from ..shop_range import session as pot
from ..shop_range.followup import effects
from ..reward_family.belt_survey import permissions


class House:
    def __init__(self,ui,core):self.ui,self.core,self.provider=ui,core,ui.checked.provider
    def rights(self):
        raw=self.core._session._current;v=raw.raw_base;rights={}
        for j,item in enumerate(v[17:17+int(v[16])]):
            if not item:continue
            for aid,eid in ((105+j,75+j),(70+j,50+5*j)):
                if aid<105 and item not in pot.OUTSIDE:continue
                if not raw.backend_mask[eid] or not any((x.policy_id,x.simulator_id)==(aid,eid) for x in raw.bindings):continue
                if aid<105:
                    test=self.core._session._env.clone();st=effects.reader().streams(test)[0] if item==effects.BREW else None
                    if not test.step(eid):continue
                    w=tuple(test.observe())
                    if not (effects.check_brew(v,w,j,st,effects.reader().streams(test)[0]) if item==effects.BREW else pot.drank(v,w,j)):continue
                rights[aid]=('held',eid)
        return rights
    @property
    def _actions(self):return self.ui._actions|self.rights()
    def frame(self):
        f=self.ui.frame();extra=self.rights()
        return Frame(f.token,replace(f.policy,mask189=tuple(i in self.ui._actions or i in extra for i in range(189)),
                              unknown_actions=tuple(i for i in f.policy.unknown_actions if i not in extra)))
    def step(self,a,*,token):
        ui=self.ui
        if a not in self.rights():return ui.step(a,token=token)
        with ui._lock,self.core._lock:
            prev=self.provider.peek();v=prev.base
            require(ui._active and ui.frame().token==token and ui._provider.peek()==ui._packet,'Expired Tiny House decision')
            j=a-(70 if a<105 else 105);src=self.core._current;env=self.core._session._env
            init=effects.reader().streams(env)[0] if v[17+j]==effects.BREW and a<105 else None
            self.core.step(a,frame_id=src.frame_id,action_version=src.action_version);after=self.provider.peek();w=after.base
            if a>=105:
                expected=list(v);expected[17+j]=0;expected[322:706]=w[322:706]
                require(tuple(expected)==w,'Wrong physical bottle discarded in Tiny House')
            elif v[17+j]==effects.BREW:require(effects.check_brew(v,w,j,init,effects.reader().streams(env)[0]),'Wrong Tiny House refill')
            else:require(pot.drank(v,w,j),'Unexpected Tiny House potion effect')
            require(after.step_count==prev.step_count+1 and all(v[k:k+5]==w[k:k+5] for k in range(322,706,6)),
                    'Using the held bottle changed the reward')
            ui._packet=ui._provider.peek();ui._epoch+=1;ui._publish();return self.frame()

class GiftMixin:
    def _capture(self,source):
        f=super()._capture(source)
        if type(self._reward) is old.TinyHouseReward:
            self._reward=House(self._reward,self._delegate)
            return super()._capture(source)
        return f

def project(f,engine):
    owner=engine._inner.delegate._reward
    if f.page not in ('COMBAT_REWARD','CARD_REWARD') or set(f.action_gaps)-{'native_reward_legal_oracle_partial','inventory_or_claim_actions_unverified'}:return f
    if isinstance(owner,House):
        if owner.provider.peek().step_count!=f.engine_steps:return f
    elif type(owner) is old.BellReward:
        if owner.preview or owner.provider.peek()!=owner.packet or owner.packet.step_count!=f.engine_steps:return f
        actual=old.physical(owner.provider,owner.packet)
        if actual!=owner.rows or [int(r[1]) for r in actual if r[0]==2]!=[int(f.state.vector[k+1]) for k in range(322,706,6) if f.state.vector[k]==2]:return f
    else:return f
    v=owner.frame().policy;buttons={a for a,k in enumerate(f.supported_actions) if k}
    expected=permissions(f)
    if expected is None or expected!=buttons or set(owner._actions)!=buttons:return f
    ruled_out={70+j for j,x in enumerate(f.state.vector[17:17+int(f.state.vector[16])]) if x and x not in pot.OUTSIDE}
    if set(v.unknown_actions)-ruled_out:return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
