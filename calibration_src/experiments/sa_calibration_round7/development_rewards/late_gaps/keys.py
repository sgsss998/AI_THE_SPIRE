"""Keep burning-elite loot independent and preserve both Prayer Wheel groups with Sozu."""
from types import SimpleNamespace
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...reward_carry import emerald
from ...elite_claims import session as elites
from ...advanced_choices import rewards as menus
from ...special_loot import session as cards
from .. import session as dev
from ..encounters import session as room

class Green(emerald.Emerald):
    _physical=_local_dependencies(emerald.Emerald._physical,pickups=SimpleNamespace(COUNTS=dev.counter))
    def step(self,a,*,token):
        if self.choices.get(a,(None,))[0]=='relic':
            return dev.Elite.step(self,a,token=token)
        return super().step(a,token=token)

class TwoSets(cards.SpecialLoot):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.rows=self._read();v=self.p.base;held=dict(room.game.relics(v))
        width=max(1,3+(room.prev.Q in held)-2*(room.prev.combat.BUSTED in held))
        require(room.SOZU in held and cards.WHEEL in held and room.held(v)
                and cards.card_groups(self.rows)==[0,1] and all(sum(x[0]==1 and x[3]==i for x in self.rows)==width for i in (0,1))
                and sum(r[0]==4 for r in self.rows)==1 and not any(r[0]==2 for r in self.rows),'Wrong Sozu wheel package')
        for j,x in enumerate(self.rows):
            if x[0]!=3:continue
            env=provider.backend._env.clone()
            require(env.is_valid(81+j) and env.step(81+j) and tuple(env.observe()[:112])==v[:112]
                    and room.game.deck(env.observe())==room.game.deck(v),'Sozu potion changed player assets')
        env=provider.backend._env
        for j,row in enumerate(self.rows):
            if row[0] not in (1,4):continue
            trial=env.clone()
            require(trial.is_valid(81+j) and trial.step(81+j),'Unbound Wheel receipt')
            w=tuple(trial.observe());want=list(v[:112]);deck=room.game.deck(v)
            if row[0]==1:
                want[22]+=1;deck+=((row[1],row[2]),)
            else:want[2]+=row[1]
            require(w[:112]==tuple(want) and room.game.deck(w)==deck,'Wheel changed other assets')
        self.bundle,self.memory,self.active=None,set(),True;self._publish()
    _read=room.Room._read
    def _publish(self):
        super()._publish()
        for a,(op,j) in self.choices.items():
            if op=='potion':
                self.choices[a]=('dismiss',j);self._actions[a]=('dismiss',81+j)
    def step(self,a,*,token):
        if self.choices.get(a,(None,))[0]=='dismiss':
            return elites.Elite.step(self,a,token=token)
        return super().step(a,token=token)

def install(engine):
    owner=engine._inner.delegate;previous=owner._capture
    def capture(source):
        before=owner._prior
        f=previous(source)
        if f.page!='REWARD_UNVERIFIED' or owner._reward is not None or not before or source.done or before.engine_steps+1!=source.engine_steps:return f
        v,w=before.state.vector,source.state.vector
        if (v[6:8]!=(9,1) or w[6:10]!=(2,0,v[8],0) or not w[0] or v[3:6]!=w[3:6] or room.game.deck(v)!=room.game.deck(w)
                or list(dict(room.game.relics(v)))!=list(dict(room.game.relics(w))) or not room.enemy_receipt(owner._provider.backend._env,source.engine_steps)):return f
        try:
            if w[8]==4 and not w[13]:
                reward=Green(owner._provider,owner._delegate);idx=reward.choices.get(reward.relic_control)
                if not idx:return f
                rid=reward.rows[idx[1]][1];env=owner._provider.backend._env.clone();a=81+idx[1]
                require(env.is_valid(a) and env.step(a) and room.game.relics(env.observe())==room.game.relics(w)+((rid,dev.counter[rid]),)
                        and tuple(env.observe()[:23])==w[:23] and room.game.deck(env.observe())==room.game.deck(w),'Independent burning relic changed other assets')
            elif w[8]==5:reward=TwoSets(owner._provider,owner._delegate)
            else:return f
        except Unsupported:return f
        owner._reward=reward
        return previous(source)
    owner._capture=capture;return engine

extra=_local_dependencies(menus.project,SOURCES=menus.SOURCES+(TwoSets,))
def project(f,e):return extra(elites.project(f,e),e)
