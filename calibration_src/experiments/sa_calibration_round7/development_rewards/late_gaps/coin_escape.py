"""An elite Old Coin credits 300 gold; Smoke Bomb also resets Stone Calendar on victory."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported,require
from ...advanced_choices import rewards as menus
from ...special_loot import smoke
from ...elite_claims import session as elites
from ..encounters import session as room
from ...shop_range.followup import effects
from ...event_results import session as game

CALENDAR=game.relic_id('STONE_CALENDAR')
class Coin(elites.Elite):
    def __init__(self,provider,core):
        super().__init__(provider,core);v=self.p.base
        require([r[1] for r in self.rows if r[0]==2]==[menus.COIN] and menus.COIN not in dict(game.relics(v))
                and not {menus.IDOL,menus.ECTO}&set(dict(game.relics(v))),'Old Coin amount cannot be certified')
    _read=room.Room._read
    def step(self,a,*,token):
        if a!=self.relic_control:return super().step(a,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek(),'Expired Old Coin choice')
        self.active=False;before=self.p;_,j=self.choices[a];remain=self.rows.copy();remain.pop(j)
        env=self.provider.backend._env;start=effects.reader().streams(env)[1]
        self.p=self.provider.step(81+j);self.rows=self._read()
        require(before.step_count+1==self.p.step_count and self.rows==remain
                and menus.coin_or_original(before.base,self.p.base,'relic',menus.COIN,start,effects.reader().streams(env)[1]),
                'Wrong Old Coin receipt or missing remaining reward')
        self.active=True;self._publish();return self.view

def escaped(before,source,action):
    if not before:return False
    v,w=before.state.vector,source.state.vector
    if v[6:10] not in ((9,1,4,0),(9,1,5,0)) or w[6:8]!=(2,0):return False
    old=dict(game.relics(v));new=dict(game.relics(w))
    if old.get(CALENDAR,0)<=0 or new.get(CALENDAR)!=0:return False
    joined=list(v);index=next(i for i in range(32,112,2) if v[i]==CALENDAR);joined[index+1]=0
    return smoke.escaped(replace(before,state=replace(before.state,vector=tuple(joined))),source,action)

def install(engine):
    owner=engine._inner.delegate;old=owner._capture
    def capture(source):
        previous=owner._prior;smoked=getattr(owner,'_smoke_input',None)
        f=old(source)
        if (not previous or previous.engine_steps+1!=source.engine_steps or owner._reward is not None or f.page!='REWARD_UNVERIFIED'
                or source.done):return f
        v,w=previous.state.vector,source.state.vector
        try:
            if escaped(previous,source,smoked):reward=smoke.EmptySmokeLoot(owner._provider,owner._delegate)
            elif (v[6:10]==(9,1,4,0) and w[6:10]==(2,0,4,0) and v[3:6]==w[3:6] and w[0]>0 and game.deck(v)==game.deck(w)
                  and list(dict(game.relics(v)))==list(dict(game.relics(w))) and room.enemy_receipt(owner._provider.backend._env,source.engine_steps)):
                reward=Coin(owner._provider,owner._delegate)
            else:return f
        except Unsupported:return f
        owner._reward=reward;return old(source)
    owner._capture=capture;return engine

def project(f,e):return elites.project(f,e)
