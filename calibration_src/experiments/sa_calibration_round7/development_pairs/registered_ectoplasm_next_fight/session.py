"""A second-act Chosen drops an uncollectible purse and a real three-card or Bowl choice."""
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_ectoplasm_guardian_bowl import session as first

base,star=first.base,first.star
HELD=first.HELD|{base.GAME.relic_id('PHILOSOPHERS_STONE')}
class Chosen(star.cards.SpecialLoot):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=self._read()
        require([r[0] for r in self.rows]==[4,1,1,1,6,14] and self.rows[0][1]==10 and
                not any(self.p.base[17:22]),'Unverified Chosen rewards or potion inventory')
        self.bundle,self.memory,self.active=None,set(),True;self._publish()
    def _read(self):return base.rows_for(self.p,self.provider,rooms=(5,))
    def step(self,a,*,token):
        if self.choices.get(a,(None,))[0]!='gold':return super().step(a,token=token)
        require(self.active and self.token==token and self.provider.peek()==self.p,'Expired Chosen purse')
        _,j=self.choices[a];old=self.p;remaining=self.rows[:j]+self.rows[j+1:];self.active=False
        self.p=self.provider.step(81+j);self.rows=self._read()
        require(self.p.step_count==old.step_count+1 and self.p.base[:112]==old.base[:112]
                and base.GAME.deck(self.p.base)==base.GAME.deck(old.base) and self.rows==remaining,
                'A blocked purse changed other supplies')
        self.active=True;self._publish();return self.view
def install(engine):
    if getattr(engine,'_registered_chosen_blocked_gold',False):return engine
    engine._registered_chosen_blocked_gold=True;owner=engine._inner.delegate;previous=owner._capture
    def capture(source):
        before=owner._prior;frame=previous(source)
        if not before or frame.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done:return frame
        v,w=before.state.vector,source.state.vector
        if (v[5:10]!=(20,9,1,5,0) or w[5:10]!=(20,2,0,5,0) or v[:6]!=w[:6] or w[4]!=2 or w[0]<=0
            or frozenset(dict(base.GAME.relics(v)))!=HELD or base.GAME.relics(v)!=base.GAME.relics(w)
            or base.GAME.deck(v)!=base.GAME.deck(w) or before.engine_steps+1!=source.engine_steps):return frame
        actors=star.combat.enemy_receipt(engine._source._env,source.engine_steps)
        if len(actors)!=1 or actors[0]['id']!='CHOSEN' or actors[0]['hp'] or actors[0]['escaping']:return frame
        try:reward=Chosen(owner._provider,owner._delegate)
        except Unsupported:return frame
        owner._reward=reward;return previous(source)
    owner._capture=capture;return engine
project=bind(star.project,Stars=Chosen)
