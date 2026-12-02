"""Ordinary A20 victory rewards from a witnessed Looter or a lone Philosopher's Stone."""
from dataclasses import replace
from uuid import uuid4
from experiments.compact_decisions193 import DecisionEngine, make_session as upstream
from experiments.public_hand_fees.session import SUFFIX
from experiments.reward_relic_scope.combined import _ScopedSetup
from experiments.reward_relic_scope.session import ScopedRewardUI, _OrdinaryRewardControls
from experiments.reward_ui_adapter.adapter import (
    CARD,END,EXIT,Frame,GOLD,MAP,OVERVIEW,POTION,RewardSession,START,WIDTH,Exit,Unsupported,read_rows,require)
from silent_env.observation import schema

E=schema()['enums']
STONE=E['RelicId']['PHILOSOPHERS_STONE']
LOOTER=E['MonsterId']['LOOTER']+1
FEATURE='+ordinary-reward-source-v1'


def opening(before,after):
    if before is None or after is None:
        return None
    a,b=before.state.vector,after.state.vector
    if (after.engine_steps!=before.engine_steps+1 or before.done or after.done or a[3:6]!=b[3:6]
       or a[3]<=0 or a[4:10]!=(1,20,9,1,5,0) or b[6:10]!=(2,0,5,0) or a[2]!=b[2]
       or a[16:26]!=b[16:26] or a[32:112]!=b[32:112] or a[706:898]!=b[706:898]):
        return None
    ids=tuple(a[k] for k in range(993,1253,52) if a[k])
    if a[32:112]==(STONE+1,0)+(0,)*78 and a[23]==1:
        return 'stone'
    if (ids==(LOOTER,) and a[994]>0 and a[997:1000]==(0,0,1) and a[23] in (0,1)
            and a[32:112]==(((E['RelicId']['RING_OF_THE_SNAKE']+1,0)+(0,)*78) if a[23] else (0,)*80)):
        return 'looter'
    return None


class StoneControls(_OrdinaryRewardControls):
    def __init__(self,provider):
        self.provider=provider
        self.baseline=(STONE+1,0)
        self.last=None
        self._raw(provider.peek())

    def _raw(self,pkt):
        b=pkt.base
        require(b[3]>0 and b[4:10]==(1,20,2,0,5,0) and not pkt.event and b[23]==1
                and pkt.relic_ids==(f'other:{STONE}',) and b[32:112]==self.baseline+(0,)*78,
                'Unverified relic or ordinary room')
        self.last=pkt
        vals=list(b);vals[23]=0;vals[32:112]=(0,)*80
        return replace(pkt,relic_ids=(),base=tuple(vals))


class StoneUI(ScopedRewardUI):
    def __init__(self,provider):
        self.checked=StoneControls(provider)
        RewardSession.__init__(self,self.checked)


class SinglePacket:
    def __init__(self,packet):
        self.packet=packet

    def peek(self):
        return self.packet


def double_page(packet):
    """Validate the remaining ordinary reward after removing the first physical gold row."""
    b=packet.base
    require(b[3]>0 and b[4:10]==(1,20,2,0,5,0) and not packet.event,'Not an ordinary Act 1 reward')
    indices=[i for i in range(64) if b[START+WIDTH*i]==GOLD]
    require(len(indices)==2 and indices[0]==0 and indices[1]==1,'Expected ordered returned and regular gold')
    first,second=[tuple(b[START+WIDTH*i:START+WIDTH*i+WIDTH]) for i in indices]
    require(first==(GOLD,first[1],0,0,0,1) and second==(GOLD,second[1],0,0,0,1)
        and first[1]>0 and first[1]==int(first[1]) and 10<=second[1]<=20 and packet.mask146[81:83]==(1,1),
        'Unreviewed gold values or availability')
    vals=list(b);vals[START:START+WIDTH]=(0,)*WIDTH
    mask=list(packet.mask146);mask[81]=0
    single=replace(packet,base=tuple(vals),mask146=tuple(mask))
    rows=read_rows(single)
    require(len(rows[CARD])==3 and len(rows[GOLD])==1 and len(rows[POTION])<=1,'Unreviewed Looter reward layout')
    view=RewardSession(SinglePacket(single)).frame().policy
    return first,rows,view


class LooterUI:
    """Expose visible items. Until stolen funds settle, only the native-verified first claim and exit are admitted."""
    def __init__(self,provider):
        self.p=provider
        self.before=provider.peek()
        first,self.other,ordinary=double_page(self.before)
        b=list(ordinary.base1761)
        require(not any(b[END-WIDTH:END]),'No public slot for returned gold')
        b[START+WIDTH:END]=b[START:END-WIDTH]
        # Gold arg1 is 1 exclusively on this candidate's visibly returned-purse row.
        b[START:START+WIDTH]=(GOLD,first[1],1,0,0,1)
        m=tuple(i in (110,171) for i in range(189))
        unknown={i+1 for i in range(110,169) if ordinary.mask189[i]}
        unknown.update(i+1 if 110<=i<169 else i for i in ordinary.unknown_actions)
        self.initial=Frame((uuid4().hex,0),replace(ordinary,base1761=tuple(b),mask189=m,unknown_actions=tuple(sorted(unknown))))
        self.follow=None
        self.closed=False

    @property
    def _actions(self):
        if self.follow:return self.follow._actions
        return {110:('stolen_gold',81),171:('proceed',self.other[EXIT][0][0])}

    def frame(self):
        require(not self.closed,'Expired stolen-gold decision')
        return self.follow.frame() if self.follow else self.initial

    def step(self,action,*,token):
        require(not self.closed and token==self.frame().token,'Expired reward token')
        if self.follow:return self.follow.step(action,token=token)
        require(action in (110,171) and self.p.peek()==self.before,'Unknown initial action or changed source')
        self.closed=True
        if action==171:
            out=self.p.step(self.other[EXIT][0][0]);b=out.base
            require(out.step_count==self.before.step_count+1 and b[6:8]==(MAP,0)
                and b[0:3]==self.before.base[0:3] and b[16:112]==self.before.base[16:112]
                and b[706:898]==self.before.base[706:898],'Leaving changed unclaimed assets')
            return Exit()
        out=self.p.step(81)
        remaining=read_rows(out)
        require(out.step_count==self.before.step_count+1 and out.base[2]==self.before.base[2]+self.before.base[START+1]
            and out.base[0:2]==self.before.base[0:2] and out.base[3:112]==self.before.base[3:112]
            and out.base[706:898]==self.before.base[706:898] and out.relic_ids==self.before.relic_ids
            and all([r for _,r in remaining[k]]==[r for _,r in self.other[k]] for k in remaining),'Incorrect stolen-gold settlement')
        self.follow=RewardSession(self.p);self.closed=False
        return self.follow.frame()


class SourceSetup(_ScopedSetup):
    _prior=None
    _thief_start=None

    def reset(self,*args,**kwargs):
        self._thief_start=None
        return super().reset(*args,**kwargs)

    def reset_fixture(self,*args,**kwargs):
        self._thief_start=None
        return super().reset_fixture(*args,**kwargs)

    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            self._prior=self._delegate._current
            try:return super().step(action_id,frame_id=frame_id,action_version=action_version)
            finally:self._prior=None

    def _capture(self,source):
        before=self._prior
        vec=source.state.vector
        if vec[6]==9:
            loc=(vec[3],vec[10],vec[11])
            wallet=vec[2]
            if (before is not None and before.state.vector[6]==MAP and source.engine_steps==before.engine_steps+1
                    and vec[4:10]==(1,20,9,1,5,0) and vec[993]==LOOTER and not any(vec[1045:1253])
                    and vec[902]==0 and wallet==before.state.vector[2]):
                self._thief_start=(loc,wallet,wallet)
            elif self._thief_start:
                old_loc,first,last=self._thief_start
                self._thief_start=(loc,first,wallet) if loc==old_loc and 0<=wallet<=last else None
        elif vec[6]!=OVERVIEW:
            self._thief_start=None
        if self._reward is None:
            kind=opening(self._prior,source)
            try:
                if kind=='stone':self._reward=StoneUI(self._provider)
                elif kind=='looter' and self._thief_start:
                    loc,initial,last=self._thief_start
                    packet=self._provider.peek()
                    require(loc==(vec[3],vec[10],vec[11]) and vec[2]==last
                            and initial-last==packet.base[START+1],'Returned gold differs from observed loss')
                    self._reward=LooterUI(self._provider)
            except Unsupported:
                pass
        return super()._capture(source)


class RewardSourcesMixin:
    def __init__(self):
        super().__init__()
        require(type(self._inner.delegate) is _ScopedSetup and self._current is None,'Expected unstarted supported reward stack')
        self._inner.delegate=SourceSetup(core=self._inner._core)


class RewardEngine(RewardSourcesMixin,DecisionEngine):
    pass


def make_session(backing=None):
    owner=RewardEngine() if backing is None else backing
    require(isinstance(owner,RewardSourcesMixin),'Expected source-aware backing')
    return RewardSourceSession(upstream(owner))


class RewardSourceSession:
    """Add a state version without changing request or mask semantics; the A193 frame ID stays delegated."""
    def __init__(self,delegate):
        self.delegate=delegate

    @staticmethod
    def _view(frame):
        current=frame.state.state_version
        require(current.endswith(SUFFIX) and FEATURE not in current,'Unexpected S3118 version')
        return replace(frame,state=replace(frame.state,state_version=current.removesuffix(SUFFIX)+FEATURE+SUFFIX))

    def reset(self,*args,**kwargs):return self._view(self.delegate.reset(*args,**kwargs))
    def reset_fixture(self,*args,**kwargs):return self._view(self.delegate.reset_fixture(*args,**kwargs))
    def step(self,*args,**kwargs):return self._view(self.delegate.step(*args,**kwargs))
    def real_action_mask(self,*,frame_id):return self.delegate.real_action_mask(frame_id=frame_id)
    def route_columns(self,*,frame_id):return self.delegate.route_columns(frame_id=frame_id)
