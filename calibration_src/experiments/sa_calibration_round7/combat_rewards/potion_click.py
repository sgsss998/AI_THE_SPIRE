"""The ordinary and event potion rows can be clicked even when no new potion can enter the belt."""
from dataclasses import replace
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Frame,require
from silent_env.runtime import StaleFrameError
from ..event_rewards import session as items
from .session import MonsterDiscard


class PotionRewardControls:
    def __init__(self,reward,core):
        self.reward=reward
        self.core=core
        self.event=isinstance(reward,items.EventRewards)
        self.provider=reward.provider if self.event else reward.reward.checked.provider
        self.epoch=uuid4().hex

    def _supplement(self,view):
        p=self.provider.peek()
        b=p.base
        held=items.SOZU in dict(items.events.relics(b))
        capacity=int(b[16])
        full=all(b[17:17+capacity])
        bindings={(x.policy_id,x.simulator_id) for x in self.core._current.action_bindings}
        extra={105+i:('free',75+i) for i in range(capacity) if b[17+i] and (105+i,75+i) in bindings
               and p.mask146[75+i] and not view.mask189[105+i]}
        if view.page!='COMBAT_REWARD' or not (held or full):
            return extra
        actual=[(i,int(b[323+6*i])) for i in range(64) if b[322+6*i]==3]
        visible=[(i,int(view.base1761[323+6*i])) for i in range(64) if view.base1761[322+6*i]==3]
        require([n for _,n in actual]==[n for _,n in visible],'Visible potion positions lost their source')
        for (rid,_),(slot,_) in zip(actual,visible):
            if held:
                require(bool(p.mask146[81+rid]),'Sozu potion is missing its real dismissal')
            else:
                require(not p.mask146[81+rid],'A full-belt pickup would mutate the reward')
            extra[110+slot]=('dismiss',81+rid) if held else ('full',None)
        return extra

    @property
    def _actions(self):
        return self.reward._actions|self._supplement(self.reward.frame().policy)

    def frame(self):
        ui=self.reward.frame()
        extra=self._supplement(ui.policy)
        v=list(ui.policy.base1761);mask=list(ui.policy.mask189)
        for aid,(kind,_) in extra.items():
            mask[aid]=True
            if kind in ('full','dismiss'):
                v[327+6*(aid-110)]=1
        view=replace(ui.policy,base1761=tuple(v),mask189=tuple(mask),unknown_actions=tuple(i for i in ui.policy.unknown_actions if i not in extra))
        return Frame((self.epoch,ui.token),view)

    def step(self,aid,*,token):
        before_ui=self.reward.frame()
        if token!=(self.epoch,before_ui.token):
            raise StaleFrameError('Expired potion row')
        extra=self._supplement(before_ui.policy)
        if aid not in extra:
            return self.reward.step(aid,token=before_ui.token)
        old=self.provider.peek()
        kind,eid=extra[aid]
        self.epoch=uuid4().hex
        if kind=='full':
            # The original returns false and leaves its visible reward list and inventory intact.
            return self.frame()
        if kind=='free':
            src=self.core._current
            self.core.step(aid,frame_id=src.frame_id,action_version=src.action_version)
            new=self.provider.peek()
        else:
            new=self.provider.step(eid)
        a,b=old.base,new.base
        expected=list(a[:322])
        rows=[tuple(a[i:i+5]) for i in range(322,706,6) if a[i]]
        if kind=='free':
            expected[17+aid-105]=0
        else:
            rows.pop(eid-81)
        require(tuple(expected)==b[:322] and rows==[tuple(b[i:i+5]) for i in range(322,706,6) if b[i]]
                and a[706:]==b[706:] and new.step_count==old.step_count+1,'Wrong belt slot or potion reward removed')
        if self.event:
            self.reward.packet=new
            self.reward.rows=items.rows(self.provider,new)
            self.reward._publish()
        else:
            ui=self.reward.reward
            ui._epoch+=1
            ui._packet=ui.checked._raw(new)
            ui._publish()
        return self.frame()


class PotionRewardMixin:
    def _capture(self,source):
        out=super()._capture(source)
        if out.page in ('COMBAT_REWARD','CARD_REWARD') and isinstance(self._reward,(MonsterDiscard,items.EventRewards)):
            self._reward=PotionRewardControls(self._reward,self._delegate)
            return super()._capture(source)
        return out


def public_mask(frame,engine):
    """All current physical choices plus proceed/back and the potion belt, checked against original CM."""
    controls=engine._inner.delegate._reward
    if not isinstance(controls,PotionRewardControls) or frame.page not in ('COMBAT_REWARD','CARD_REWARD'):
        return frame
    from experiments.reward_mask_parity193.session import OUTSIDE
    v=frame.state.vector
    expected={177 if frame.page=='CARD_REWARD' else 171}
    rows=[(j,v[322+6*j:328+6*j]) for j in range(64) if v[322+6*j] and not v[326+6*j]]
    for j,r in rows:
        if r[0] not in (1,2,3,4,15) or j>=60:
            return frame
        expected.add(110+j)
    for slot in range(int(v[16])):
        potion=v[17+slot]
        if potion:
            expected.add(105+slot)
            if potion in OUTSIDE:
                expected.add(70+slot)
    mask=tuple(i in expected for i in range(len(frame.supported_actions)))
    if mask!=frame.supported_actions:
        return frame
    return replace(frame,policy_mask=mask,action_gaps=())
