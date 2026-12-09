"""Bind one regular purse and the card group when Ectoplasm and Sozu are both in play."""
from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...development_rewards.encounters import session as room
from ...development_rewards.late_gaps import box_ecto
from ...special_loot import session as cards
from ...elite_claims import session as elites
from ...deep_state.box_rewards.session import BOX

def allowed(v):
    held=room.game.relics(v);ids=set(dict(held))
    return (len(ids)==len(held)<40 and {room.ECTO,room.SOZU,BOX}<=ids<=room.prev.KNOWN|{room.ECTO,room.SOZU,BOX,room.DARK,room.ABACUS}
            and not ids&(room.prev.SCOPE_EXCEPTIONS-{room.ECTO,room.SOZU,cards.WHEEL}))

class Dual(room.Room):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek()
        self.rows=self._read();v=self.p.base;ids=dict(room.game.relics(v));seen=cards.card_groups(self.rows)
        groups=2 if cards.WHEEL in ids else 1
        width=max(1,3+int(room.prev.Q in ids)-2*int(room.prev.combat.BUSTED in ids))
        require(allowed(v) and seen==list(range(groups)) and all(sum(r[0]==1 and r[3]==g for r in self.rows)==width for g in seen)
                and sum(r[0]==4 for r in self.rows)==1 and not any(r[0]==2 for r in self.rows),'Unexpected two-relic reward layout')
        for j,row in enumerate(self.rows):
            if row[0] not in (1,3,4):continue
            clone=provider.backend._env.clone()
            require(clone.is_valid(81+j) and clone.step(81+j),'Reward has no physical action')
            before=list(v[:112]);expected=room.game.deck(v);w=tuple(clone.observe())
            if row[0]==1:
                before[22]+=1;expected=expected+((row[1],row[2]),)
            require(w[:112]==tuple(before) and room.game.deck(w)==expected,'Wallet, belt, permanent cards or relics diverged')
        self.bundle,self.memory,self.active=None,set(),True;self._publish()
    def _publish(self):
        super()._publish()
        for a,(op,j) in self.choices.items():
            if op=='potion':self.choices[a]=('dismiss',j);self._actions[a]=('dismiss',81+j)
    def step(self,a,*,token):
        if self.choices.get(a,(None,))[0]=='dismiss':return elites.Elite.step(self,a,token=token)
        return super().step(a,token=token)

def install(engine):
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        prior=owner._prior;result=old(source)
        if not prior or result.page!='REWARD_UNVERIFIED' or owner._reward is not None or source.done or prior.engine_steps+1!=source.engine_steps:return result
        v,w=prior.state.vector,source.state.vector
        if (v[6:10]!=(9,1,5,0) or w[6:10]!=(2,0,5,0) or not w[0] or v[3:6]!=w[3:6] or not allowed(w)
                or room.game.deck(v)!=room.game.deck(w) or list(dict(room.game.relics(v)))!=list(dict(room.game.relics(w)))):return result
        actors=room.enemy_receipt(owner._provider.backend._env,source.engine_steps)
        if not actors or any(m['id'] in ('LOOTER','MUGGER') or m['escaping'] for m in actors):return result
        try:owner._reward=Dual(owner._provider,owner._delegate)
        except Unsupported:return result
        return old(source)
    owner._capture=capture;return engine
project=_local_dependencies(room.menus.project,SOURCES=room.menus.SOURCES+(Dual,))
