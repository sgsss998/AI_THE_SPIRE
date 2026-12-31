"""Mind Bloom's rare relic, A20 purse, Toxic Egg upgrades and Sozu's blocked physical potion."""
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import session as star
from ...development_rewards.encounters import session as combat
from ..registered_bandit_mask_loot.source import EVENT
rid=star.game.relic_id
HELD={rid(k) for k in ('SOZU','TOXIC_EGG','MUMMIFIED_HAND','TINY_HOUSE','PEN_NIB','NUNCHAKU','OMAMORI','RUNIC_PYRAMID')}
PEN,NUN,WATCH=map(rid,('PEN_NIB','NUNCHAKU','POCKETWATCH'))
class War(star.Stars):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=self._read()
        require([r[0] for r in self.rows]==[4,1,1,1,2,3,6] and self.rows[0][1]==25 and self.rows[4][1]==WATCH
            and not any(self.p.base[17:22]),'Unverified Mind Bloom reward combination')
        self.bundle,self.memory,self.active=None,set(),True;self._publish()
    def _read(self):return combat.physical(self.provider,self.p)
    def step(self,aid,*,token):
        if self.choices.get(aid,(None,))[0]!='potion':return super().step(aid,token=token)
        require(self.active and token==self.token and self.p==self.provider.peek(),'Stale Sozu reward')
        _,j=self.choices[aid];old=self.p;remain=self.rows[:j]+self.rows[j+1:]
        self.active=False;self.p=self.provider.step(81+j);self.rows=self._read()
        require(self.p.step_count==old.step_count+1 and self.p.base[:112]==old.base[:112]
            and star.game.deck(old.base)==star.game.deck(self.p.base) and self.rows==remain,'Sozu altered player assets or another reward')
        self.active=True;self._publish();return self.view

def install(engine):
    if getattr(engine,'_registered_mindbloom_guardian',False):return engine
    engine._registered_mindbloom_guardian=True;owner=engine._inner.delegate;parent=owner._capture;advance=engine.step
    pending=None
    def step(a,*,frame_id,action_version):
        nonlocal pending
        frame=engine._current
        if frame is not None and frame.page=='DELEGATED' and 0<=a<60 and frame.state.vector[5:10]==(20,9,1,3,0):
            at=1253+(a%10)*6;card=frame.state.vector[at]
            if card and star.game.TYPES[str(int(card)-1)]=='ATTACK':pending=frame.engine_steps
        try:return advance(a,frame_id=frame_id,action_version=action_version)
        finally:pending=None
    def capture(source):
        before=owner._prior;frame=parent(source)
        if not before or frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done or pending!=before.engine_steps:return frame
        v,w=before.state.vector,source.state.vector
        current=star.game.relics(v)
        if (set(dict(current))!=HELD or v[5:10]!=(20,9,1,3,0) or w[5:10]!=(20,2,0,3,0) or v[:6]!=w[:6] or w[4]!=3 or w[0]<=0
            or star.game.deck(v)!=star.game.deck(w) or source.engine_steps!=before.engine_steps+1
            or getattr(owner,'_carry_event',None)!=(v[3],EVENT['MINDBLOOM'])):return frame
        if any(not 1<=n<10 for k,n in current if k in (PEN,NUN)) or star.game.relics(w)!=tuple((k,n+int(k in (PEN,NUN))) for k,n in current):return frame
        actors=combat.enemy_receipt(engine._source._env,source.engine_steps)
        if len(actors)!=1 or actors[0]['id']!='THE_GUARDIAN' or actors[0]['hp'] or actors[0]['escaping']:return frame
        try:reward=War(owner._provider,owner._delegate)
        except Unsupported:return frame
        owner._reward=reward;return parent(source)
    engine.step=step;owner._capture=capture;return engine
project=bind(star.project,Stars=War)
