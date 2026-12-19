"""Expose exactly the book rolled by the Cursed Tome and its optional physical claim."""
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Exit,Frame,RewardView,Unsupported,require
from silent_env.runtime import StaleFrameError
from ..death_family.thief_rewards.observation.build import build
from ..event_rewards.session import rows
from ..event_results import session as game
from ..shop_range import session as pot

EVENT=game.schema()['enums']['Event']['CURSED_TOME']+1
BOOKS={game.relic_id(s) for s in ('NECRONOMICON','ENCHIRIDION','NILRYS_CODEX','CIRCLET')}
NECRO,CIRCLET=game.relic_id('NECRONOMICON'),game.relic_id('CIRCLET')
CURSE=game.schema()['enums']['CardId']['NECRONOMICURSE']+1
DOLL=game.relic_id('DU_VU_DOLL')


@lru_cache(maxsize=1)
def oracle():
    with TemporaryDirectory() as tmp:return build(tmp,Path(__file__).with_name('books.cpp'),'_r7_tome_books')


def install(engine):
    source=engine._source;original=source._capture;source._tome_receipt=None;source._tome_circlets=False;pending=None
    def capture():
        nonlocal pending
        e=source._env;source._tome_receipt=None
        if e.steps==0:source._tome_circlets=False
        if pending is not None and e.steps!=pending.step:
            if e.steps==pending.step+1 and oracle().settle(e,pending):source._tome_receipt=(e.steps,pending.book)
            pending=None
        f=original();v=f.raw_base
        if not f.done and v[4:10]==(2,20,1,0,3,EVENT):
            pending=oracle().prepare(e)
        return f
    source._capture=capture
    return engine


def correct_claim(v,w,book):
    """Check the core clone's exact inventory and deck before offering Take."""
    before=list(game.relics(v));held=dict(before);deck=game.deck(v);hp,max_hp,gold=v[:3]
    if book!=CIRCLET and (len(before)>=40 or book in held):return False
    if book==CIRCLET and book not in held and len(before)>=40:return False
    if book==NECRO:
        blocked=held.get(game.OMAMORI,0)>1
        if blocked:before=[(r,k-int(r==game.OMAMORI)) for r,k in before]
        else:
            if len(deck)>=96:return False
            deck+=((CURSE,0),)
            if DOLL in held:before=[(r,k+int(r==DOLL)) for r,k in before]
            if game.DARKSTONE in held:hp+=6;max_hp+=6
            if game.CERAMIC in held and game.relic_id('ECTOPLASM') not in held:
                gold+=9
                if game.relic_id('BLOODY_IDOL') in held:return False
    if book!=CIRCLET or book not in held:before.append((book,0))
    return (game.deck(w)==deck and game.relics(w)==tuple(before) and tuple(w[:3])==(hp,max_hp,gold)
            and v[3:22]==w[3:22] and v[24:32]==w[24:32] and v[112:322]==w[112:322])


class TomeReward:
    def __init__(self,provider,core,book):
        self.provider,self.core,self.book=provider,core,book
        self.p=provider.peek();self.active=True
        require(rows(provider,self.p)==((2,book,True),(6,0,True)) and book in BOOKS,'Expected one physical book and Leave')
        self._publish()

    def _publish(self):
        v=list(self.p.base);valid=rows(self.provider,self.p)
        require(valid in (((2,self.book,True),(6,0,True)),((6,0,True),)),'Different Tome reward')
        self.token=uuid4().hex;self._actions={171:('leave',81+len(valid)-1)};unknown=[]
        if len(valid)==2:
            trial=self.provider.backend._env.clone()
            if trial.is_valid(81) and trial.step(81) and correct_claim(self.p.base,tuple(trial.observe()),self.book):
                self._actions[110]=('book',81)
            else:unknown.append(110)
        for j,bottle in enumerate(v[17:17+int(v[16])]):
            if not bottle:continue
            src=self.provider.backend._current
            if src.backend_mask[75+j] and any(b.simulator_id==75+j and b.policy_id==105+j for b in src.bindings):
                self._actions[105+j]=('discard',75+j)
            else:unknown.append(105+j)
            if bottle in pot.OUTSIDE:unknown.append(70+j)
        v[322:706]=[0]*384
        if len(valid)==2:v[322:328]=[2,self.book,0,0,0,int(110 in self._actions)]
        mask=tuple(i in self._actions for i in range(189))
        self.view=Frame(self.token,RewardView(tuple(v),mask,'COMBAT_REWARD',tuple(unknown)))

    def frame(self):
        require(self.active,'Closed book reward')
        return self.view

    def step(self,a,*,token):
        if not self.active or token!=self.token or self.p!=self.provider.peek():raise StaleFrameError('Expired book reward')
        require(a in self._actions,'Not a book reward action')
        op,eid=self._actions[a];prior=self.p;v=prior.base;self.active=False
        circlets=oracle().circlets(self.provider.backend._env) if op=='book' and self.book==CIRCLET else None
        if op=='discard':
            current=self.core._current
            self.core.step(a,frame_id=current.frame_id,action_version=current.action_version)
            self.p=self.provider.peek()
        else:self.p=self.provider.step(eid)
        w=self.p.base
        require(self.p.step_count==prior.step_count+1,'Book reward did not advance exactly once')
        if op=='leave':
            require(w[6]==5 and w[:6]==v[:6] and w[10:26]==v[10:26] and game.relics(w)==game.relics(v)
                    and game.deck(w)==game.deck(v),'Leaving a book changed inventory')
            return Exit()
        if op=='book':
            require(correct_claim(v,w,self.book) and rows(self.provider,self.p)==((6,0,True),),'Wrong book settlement')
            if circlets is not None:
                oracle().set_circlets(self.provider.backend._env,circlets,self.p.step_count)
                self.provider.backend._tome_circlets=True
        else:
            expect=list(v);expect[17+a-105]=0
            require(tuple(expect)==w,'Discarding changed more than the belt')
        self.active=True;self._publish();return self.view


class TomeMixin:
    def _capture(self,source):
        before=self._prior;f=super()._capture(source)
        if not before or f.page!='REWARD_UNVERIFIED' or self._reward is not None or before.engine_steps+1!=source.engine_steps:return f
        v,w=before.state.vector,source.state.vector;proven=getattr(self._provider.backend,'_tome_receipt',None)
        if not (proven and proven[0]==source.engine_steps and v[4:10]==(2,20,1,0,3,EVENT)
                and w[3:10]==v[3:6]+(2,0,3,0) and w[:3]==(v[0]-15,v[1],v[2]) and w[0]>0
                and v[10:26]==w[10:26] and game.deck(v)==game.deck(w) and game.relics(v)==game.relics(w)):return f
        try:self._reward=TomeReward(self._provider,self._delegate,proven[1])
        except Unsupported:return f
        return super()._capture(source)


def project(f,engine):
    source=engine._source
    if getattr(source,'_tome_circlets',False) and CIRCLET in f.state.vector[32:112:2]:
        v=list(f.state.vector);slot=v[32:112:2].index(CIRCLET)
        v[33+2*slot]=1+oracle().circlets(source._env)
        f=replace(f,state=replace(f.state,vector=tuple(v)))
    if f.page!='COMBAT_REWARD' or set(f.action_gaps)-{'native_reward_legal_oracle_partial'}:return f
    owner=engine._inner.delegate._reward
    if not isinstance(owner,TomeReward) or not owner.active or owner.p.step_count!=f.engine_steps:return f
    if owner.frame().policy.unknown_actions or {i for i,b in enumerate(f.supported_actions) if b}!=set(owner._actions):return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
