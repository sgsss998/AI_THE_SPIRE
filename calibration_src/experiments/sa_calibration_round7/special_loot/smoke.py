"""A used Smoke Bomb ends an ordinary combat without awarding items."""
from experiments.reward_ui_adapter.adapter import Unsupported,require
from silent_env.observation import schema
from ..event_results import session as events
from .session import SpecialLoot,rows_for

SMOKE=schema()['enums']['Potion']['SMOKE_BOMB']+1


def escaped(before,source,aid):
    if (before is None or not isinstance(aid,int) or aid not in range(70,75)
            or not any(m.policy_id==aid and m.simulator_id==50+5*(aid-70) for m in before.action_bindings) or source.engine_steps!=before.engine_steps+1):return False
    v,w=before.state.vector,source.state.vector
    j=aid-70
    belt=list(v[17:17+int(v[16])])
    if j>=len(belt) or belt[j]!=SMOKE:return False
    belt[j]=0
    return (v[5:8]==(20,9,1) and w[5:8]==(20,2,0) and v[8]==w[8] in (4,5) and v[9]==w[9]==0 and v[:6]==w[:6]
            and v[16]==w[16] and belt==list(w[17:17+int(w[16])]) and v[32:112]==w[32:112]
            and events.deck(v)==events.deck(w) and any(v[i+1]>0 and v[i+6] for i in range(993,1253,52)))


class EmptySmokeLoot(SpecialLoot):
    def _read(self):
        return rows_for(self.p,self.provider,rooms=(4,5))

    def __init__(self,provider,core):
        self.provider=provider;self.core=core;self.p=provider.peek()
        self.rows=self._read()
        require(self.rows==[(6,0,0,0,0,1)],'Unexpected item after escape')
        self.bundle=None;self.memory=set();self.active=True
        self._publish()


class SmokeLootMixin:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            self._smoke_input=action_id
            try:return super().step(action_id,frame_id=frame_id,action_version=action_version)
            finally:self._smoke_input=None

    def _capture(self,source):
        prev=self._prior
        f=super()._capture(source)
        if (f.page!='REWARD_UNVERIFIED' or self._reward is not None or
                not escaped(prev,source,getattr(self,'_smoke_input',None))):return f
        try:self._reward=EmptySmokeLoot(self._provider,self._delegate)
        except Unsupported:return f
        return super()._capture(source)
