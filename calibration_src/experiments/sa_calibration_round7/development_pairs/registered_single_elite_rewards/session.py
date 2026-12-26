"""Bind single elite rewards whose Whetstone or War Paint ranks must be checked at actual deck positions."""
from experiments.reward_ui_adapter.adapter import Unsupported,require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_elite_generation import session as star
from ...development_rewards.encounters import session as room
from ...event_results import session as game

SOZU,ECTO,IDOL,BAG=(game.relic_id(k) for k in ('SOZU','ECTOPLASM','GOLDEN_IDOL','BAG_OF_PREPARATION'))
PARTIES=({SOZU},{ECTO,IDOL,BAG})
class Upgrades(star.Stars):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();v=self.p.base;self.rows=self._read()
        held=set(dict(game.relics(v)))
        require(held in PARTIES and [r[0] for r in self.rows]==[4,1,1,1,2,6] and self.rows[-2][1] in (star.chests.WHET,star.pickups.PAINT)
                and not any(v[17:22]),'Unmatched elite upgrade or carried inventory')
        self.bundle,self.active,self.memory=None,True,set()
        self._publish()
    def step(self,action,*,token):
        kind,j=self.choices.get(action,(None,None))
        if kind!='gold' or ECTO not in dict(game.relics(self.p.base)):return super().step(action,token=token)
        require(self.active and self.token==token and self.provider.peek()==self.p,'Expired Ectoplasm elite gold')
        before=self.p;remaining=self.rows[:j]+self.rows[j+1:]
        self.active=False;self.p=self.provider.step(81+j);after=self.p.base
        require(self.p.step_count==before.step_count+1 and before.base[:112]==after[:112] and game.deck(before.base)==game.deck(after),
                'Ectoplasm allowed a wallet or inventory change')
        self.rows=self._read();require(self.rows==remaining,'Another elite reward changed')
        self.active=True;self._publish();return self.view

def install(engine):
    if getattr(engine,'_single_elite_upgrades',False):return engine
    owner=engine._inner.delegate;previous=owner._capture;engine._single_elite_upgrades=True
    def capture(source):
        before=owner._prior;f=previous(source);w=source.state.vector
        if not before or owner._reward is not None or f.page!='REWARD_UNVERIFIED' or source.done:return f
        v=before.state.vector
        if (v[5:10]!=(20,9,1,4,0) or w[5:10]!=(20,2,0,4,0) or not w[0] or v[3:6]!=w[3:6]
                or source.engine_steps!=before.engine_steps+1 or game.deck(v)!=game.deck(w)
                or list(dict(game.relics(v)))!=list(dict(game.relics(w))) or set(dict(game.relics(v))) not in PARTIES):return f
        actors=room.enemy_receipt(engine._source._env,source.engine_steps)
        if [m['id'] for m in actors]!=['SENTRY']*3 or any(m['hp'] or m['escaping'] for m in actors):return f
        try:owner._reward=Upgrades(owner._provider,owner._delegate)
        except Unsupported:return f
        return previous(source)
    owner._capture=capture;return engine
project=bind(star.project,Stars=Upgrades)
