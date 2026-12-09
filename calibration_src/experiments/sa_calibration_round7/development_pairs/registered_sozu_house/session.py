"""Handle Tiny House's actual pick, A20 healing, Toxic Egg card ranks and the locked Sozu potion."""
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...development_rewards.extra import session as previous
from ...event_results import session as game
from ..registered_elite_generation import session as star

PARTY={game.relic_id(n) for n in ("SOZU","TOXIC_EGG","MUMMIFIED_HAND")}
class House(previous.House):
    def __init__(self,provider,core,before,state):
        self.provider,self.core,self.p=provider,core,provider.peek()
        v,w=before,self.p.base
        require(len(game.relics(v))==len(PARTY)==v[23] and set(dict(game.relics(v)))==PARTY,"Wrong Tiny House party")
        deck,potion,words=previous.house_payload(provider,v,state)
        require(w[:6]==(v[0]+5,v[1]+5,v[2],*v[3:6]) and w[10:23]==v[10:23] and w[24:26]==v[24:26]
                and game.relics(w)==game.relics(v)+((previous.HOUSE,0),) and game.deck(w)==deck
                and tuple(previous.fx.reader().streams(provider.backend._env)[1])==tuple(words),"Wrong House upgrade, health or random calls")
        self.rows=self._read()
        require([r[0] for r in self.rows]==[4,1,1,1,3,6] and self.rows[0][1]==50 and self.rows[-2][1]==potion,
                "Wrong House rewards")
        require(self.rows==previous.elites.upgraded_rows(self.rows,dict(game.relics(w))),"Unverified Toxic Egg preview")
        for j,r in enumerate(self.rows):
            if r[0] not in (1,3,4):continue
            test=provider.backend._env.clone()
            require(test.is_valid(81+j) and test.step(81+j) and test.steps==self.p.step_count+1,"Unactionable House gift")
            result=tuple(test.observe());want=list(w[:112]);newdeck=deck
            if r[0]==1:want[22]+=1;newdeck+=((int(r[1]),int(r[2])),)
            if r[0]==4:want[2]+=r[1]
            require(tuple(want)==result[:112] and newdeck==game.deck(result),"Sozu, egg, gold or physical card settlement differs")
        self.bundle,self.memory,self.active=None,set(),True;self._publish()
    def step(self,action,*,token):
        op,j=self.choices.get(action,(None,None))
        if op!="potion":return super().step(action,token=token)
        require(self.active and token==self.token and self.p==self.provider.peek(),"Stale Sozu reward")
        self.active=False;old=self.p;remaining=self.rows[:j]+self.rows[j+1:]
        self.p=self.provider.step(81+j);self.rows=self._read()
        require(self.p.step_count==old.step_count+1 and self.p.base[:112]==old.base[:112] and game.deck(self.p.base)==game.deck(old.base)
                and self.rows==remaining,"Sozu potion changed the player or another reward")
        self.active=True;self._publish();return self.view

def install(engine):
    if getattr(engine,"_sozu_house",False):return engine
    engine._sozu_house=True
    owner=engine._inner.delegate;old=owner._capture;held=None
    def capture(source):
        nonlocal held
        before=owner._prior;w=source.state.vector
        if w[5:10]==(20,3,0,8,0) and any(w[j:j+2]==(2,previous.HOUSE) for j in range(322,340,6)):
            held=(source.engine_steps,w,previous.fx.reader().streams(owner._provider.backend._env)[1])
        f=old(source)
        if (not held or not before or source.done or f.page!="REWARD_UNVERIFIED" or owner._reward is not None
                or before.engine_steps+1!=source.engine_steps or held[0]!=before.engine_steps or before.state.vector[:112]!=held[1][:112]
                or w[5:10]!=(20,2,0,8,0)):
            return f
        try:owner._reward=House(owner._provider,owner._delegate,held[1],held[2])
        except Unsupported:return f
        return old(source)
    owner._capture=capture;return engine
project=bind(star.project,Stars=House)
