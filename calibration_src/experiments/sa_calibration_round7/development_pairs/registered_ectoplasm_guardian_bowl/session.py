"""Ectoplasm blocks the Guardian purse while its separate three-card reward still admits Singing Bowl."""
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_bowl_following import session as base
from ..registered_elite_generation import session as star

rid=base.GAME.relic_id
HELD=frozenset(rid(k) for k in ('ECTOPLASM','HORN_CLEAT','SINGING_BOWL'))
def assets(v):
    return v[3:6]==(16,1,20) and frozenset(dict(base.GAME.relics(v)))==HELD and v[23]==3 and not any(v[17:22])

class Guardian(base.BossReward):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.rows=self._read()
        kinds=[r[0] for r in self.rows];names=provider.backend._backend.CARD_IDS;rare=set(base.room.load_pools()[0]['rare'])
        require(kinds==[4,1,1,1,6,14] and 71<=self.rows[0][1]<=79
                and all(names[int(r[1])-1] in rare for r in self.rows if r[0]==1),'Unverified A20 Guardian drops')
        self.bundle,self.memory,self.active=None,set(),True;self._publish()
    def _read(self):
        require(assets(self.p.base),'Unresolved Guardian reward equipment')
        return base.rows_for(self.p,self.provider,rooms=(7,))
    def step(self,a,*,token):
        if self.choices.get(a,(None,))[0]!='gold':return super().step(a,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek(),'Expired blocked gold')
        _,j=self.choices[a];old=self.p;remaining=self.rows[:j]+self.rows[j+1:]
        self.active=False;self.p=self.provider.step(81+j);self.rows=self._read()
        require(self.p.step_count==old.step_count+1 and old.base[:112]==self.p.base[:112]
                and base.GAME.deck(old.base)==base.GAME.deck(self.p.base) and remaining==self.rows,
                'Collecting blocked gold changed other assets')
        self.active=True;self._publish();return self.view

def install(engine):
    if getattr(engine,'_registered_guardian_blocked_gold',False):return engine
    engine._registered_guardian_blocked_gold=True;owner=engine._inner.delegate;parent=owner._capture
    def capture(source):
        before=owner._prior;frame=parent(source)
        if not before or frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done:return frame
        v,w=before.state.vector,source.state.vector
        if (not assets(v) or not assets(w) or v[6:9]!=(9,1,7) or w[6:10]!=(2,0,7,0)
            or v[:6]!=w[:6] or v[12:15]!=w[12:15] or base.GAME.deck(v)!=base.GAME.deck(w)
            or base.GAME.relics(v)!=base.GAME.relics(w) or before.engine_steps+1!=source.engine_steps):return frame
        actors=base.room.enemy_receipt(engine._source._env,source.engine_steps)
        if len(actors)!=1 or actors[0]['id']!='THE_GUARDIAN' or actors[0]['hp'] or actors[0]['escaping']:return frame
        try:reward=Guardian(owner._provider,owner._delegate)
        except Unsupported:return frame
        owner._reward=reward
        return parent(source)
    owner._capture=capture;return engine
project=bind(star.project,Stars=Guardian)
