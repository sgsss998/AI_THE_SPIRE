"""Bind the empty smoked-room exit, Ectoplasm boss purse, and a burning elite's Old Coin."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from experiments.reward_ui_adapter.adapter import require,Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..selection_inventory import belt
from ..special_loot.smoke import EmptySmokeLoot
from ..development_rewards.encounters import session as room
from ..deep_state.ecto_boss import session as blocked
from ..reward_carry import emerald
from ..advanced_choices import rewards as menu

@lru_cache
def source():
    with TemporaryDirectory() as tmp:
        return belt.build(tmp,Path(__file__).with_name('after_smoke.cpp'),'_r7_settled_smoke')

class Boss(blocked.Boss):
    def __init__(self,provider,core):
        bind(blocked.Boss.__init__,box_ecto=SimpleNamespace(Blocked=room.Room))(self,provider,core)
        require(room.ECTO in dict(room.game.relics(self.p.base)),'Original Ectoplasm required')

class Coin(emerald.Emerald):
    _physical=bind(emerald.Emerald._physical,pickups=SimpleNamespace(COUNTS={menu.COIN:0}))

    def step(self,a,*,token):
        op,index=self.choices.get(a,(None,None))
        if op!='relic':
            return super().step(a,token=token)
        require(self.active and self.token==token and self.provider.peek()==self.p,'Expired coin')
        prior=self.p
        remaining=self.rows.copy()
        row=remaining.pop(index)
        require(row[0:2]==(2,menu.COIN),'Wrong relic in this physical slot')
        self.active=False
        self.p=self.provider.step(81+index)
        self.rows=self._read()
        require(self.p.step_count==prior.step_count+1 and self.rows==remaining
                and menu.coin_or_original(prior.base,self.p.base,'relic',menu.COIN,(),()),'Incorrect coin settlement')
        self.active=True
        self._publish()
        return self.view

def install(engine):
    owner=engine._inner.delegate
    parent=owner._capture
    def capture(frame):
        previous=owner._prior
        base=parent(frame)
        if not previous or frame.done or base.page!='REWARD_UNVERIFIED' or owner._reward is not None:
            return base
        v,w=previous.state.vector,frame.state.vector
        if (frame.engine_steps!=previous.engine_steps+1 or v[3:6]!=w[3:6] or v[6:8]!=(9,1)
                or w[6:8]!=(2,0) or v[8:10]!=w[8:10] or w[9] or not w[0] or room.game.deck(v)!=room.game.deck(w)
                or list(dict(room.game.relics(v)))!=list(dict(room.game.relics(w)))):
            return base
        env=engine._source._env
        if w[8] in (4,5) and source().cleared(env,frame.engine_steps):
            cls=EmptySmokeLoot
        elif w[8]==7 and w[4] in (1,2) and room.ECTO in dict(room.game.relics(w)) and room.enemy_receipt(env,frame.engine_steps):
            cls=Boss
        elif w[8]==4 and not w[13] and not {menu.ECTO,menu.IDOL}.intersection(dict(room.game.relics(w))) and room.enemy_receipt(env,frame.engine_steps):
            cls=Coin
        else:
            return base
        try:
            receipt=cls(owner._provider,owner._delegate)
            if cls is Coin:
                require(sum(r[0]==2 and r[1]==menu.COIN for r in receipt.rows)==1,'Old Coin missing')
        except Unsupported:
            return base
        owner._reward=receipt
        return parent(frame)
    owner._capture=capture
    return engine

project=bind(menu.project,SOURCES=menu.SOURCES+(EmptySmokeLoot,Boss,))
