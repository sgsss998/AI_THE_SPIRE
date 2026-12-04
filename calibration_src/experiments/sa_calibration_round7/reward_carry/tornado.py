"""A chest's blue key forfeits Bottled Tornado. Its alternative binds exactly one permanent power."""
from dataclasses import replace
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Frame,RewardView,Unsupported,require
from silent_env.canonical_choices import ActionBinding
from ..shop_extra.session import BOTTLES,CARD_TYPES
from ..linked_loot.bottle import current_deck,observer,witness
from ..treasure_claims import session as chest

R=chest.relic_id('BOTTLED_TORNADO')
PAGE='CHEST_BOTTLE_POWER'

def grid(env):
    cards=observer().deck(env);meta=witness().describe(env);rows=meta['rows']
    slots=[j for j,c in enumerate(cards) if CARD_TYPES[str(c[0]-1)]=='POWER' and not c[3]]
    if (not slots or len(slots)!=len(rows) or len(slots)>60 or not meta['active'] or meta['task']!=7
            or meta['required']!=1 or meta['selected'] or meta['steps']!=env.steps):return ()
    mapped=[]
    for i,(cid,up,j) in enumerate(rows):
        if j not in slots or cards[j][:2]!=(cid+1,up):return ()
        mapped.append((j,i))
    return tuple(sorted(mapped,reverse=True)) if sorted(j for j,i in mapped)==slots else ()

def install(engine):
    source=engine._source;old=source._capture
    def capture():
        f=old();v=f.raw_base;source._tornado_slots=()
        if (v[5:10]!=(20,4,0,6,0) or v[26:29]!=(7,1,0) or set(v[32:112:2])&BOTTLES!={R}
                or f.packet_sha256!=f.choice_metadata['packet_sha256']):return f
        slots=grid(source._env);raw=f.choice_metadata['choices']
        if not slots or len(raw)!=len(slots) or any(81<=b.simulator_id<=144 for b in f.bindings):return f
        cards=observer().deck(source._env)
        for j,i in slots:
            d=raw[i]
            if (not d['described'] or not d['legal'] or not f.backend_mask[81+i] or d['slot']!=i or d['sim_action']!=81+i
                    or d['kind_name']!='CARD' or d['parameters'][:2]!=cards[j][:2]
                    or d['source_ref']['container']!='gc.info.toSelectCards.public_grid'):return f
        source._tornado_slots=slots
        source._current=replace(f,bindings=f.bindings+tuple(ActionBinding(110+i,81+i,'chest_bottle_power',i) for j,i in slots))
        return source._current
    source._capture=capture
    shell=engine._inner;prior=shell._sync
    def sync(f):
        z=prior(f)
        if (f.page==PAGE and z.page=='GRID_UNVERIFIED' and source._tornado_slots and shell._page is None
                and shell.delegate._current is f and z.engine_steps==f.engine_steps):
            shell._current=replace(z,page=PAGE,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=f.action_gaps)
            return shell._current
        return z
    shell._sync=sync;return engine

class Tornado(chest.Treasure):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=chest.physical(provider,self.p)
        require((2,R) in self.rows and not BOTTLES.intersection(dict(chest.relics(self.p.base))),'Wrong bottle pickup')
        self.active=True;self.selecting=False;self._publish()
    def _publish(self):
        if self.selecting:
            slots=self.provider.backend._tornado_slots;require(bool(slots),'Missing physical grid')
            v=list(self.p.base);v[322:706]=[0]*384;self._actions={}
            for k,(j,i) in enumerate(slots):
                v[322+6*k:328+6*k]=self.p.base[322+6*i:328+6*i]
                self._actions[110+k]=('power',81+i)
            pending=[]
            for j,potion in enumerate(v[17:17+int(v[16])]):
                if not potion:continue
                if any((x.policy_id,x.simulator_id)==(105+j,75+j) for x in self.core._current.action_bindings) and self.p.mask146[75+j]:
                    self._actions[105+j]=('grid_discard',75+j)
                else:pending.append(105+j)
                if potion in chest.belt.OUTSIDE:pending.append(70+j)
            self.token=uuid4().hex
            self.view=Frame(self.token,RewardView(tuple(v),tuple(i in self._actions for i in range(189)),PAGE,tuple(pending)));return
        super()._publish()
        if (2,R) in self.rows:
            i=self.rows.index((2,R));a=110+i;trial=self.provider.backend._env.clone()
            if trial.is_valid(81+i) and trial.step(81+i) and grid(trial):
                self._actions[a]=('bottle',81+i);ui=self.view.policy
                self.view=Frame(self.token,replace(ui,mask189=tuple(n in self._actions for n in range(189)),
                                                    unknown_actions=tuple(n for n in ui.unknown_actions if n!=a)))
    def step(self,a,*,token):
        op,eid=self._actions.get(a,(None,None))
        if op=='grid_discard':
            require(self.active and self.selecting and self.token==token and self.p==self.provider.peek(),'Expired bottle-grid discard')
            before=self.p;old=before.base;src=self.core._current
            self.core.step(a,frame_id=src.frame_id,action_version=src.action_version);self.p=self.provider.peek()
            want=list(old);want[17+a-105]=0
            require(self.p.step_count==before.step_count+1 and tuple(want)==self.p.base,'Wrong bottle-grid discard')
            self._publish();return self.view
        if op not in ('bottle','power'):return super().step(a,token=token)
        require(self.active and self.token==token and self.p==self.provider.peek(),'Consumed power bottle')
        self.active=False;before=self.p;v=before.base
        if op=='bottle':
            self.p=self.provider.step(eid);w=self.p.base;remaining=[x for x in self.rows if x[0] not in (2,5)]
            require(chest.relics(w)==chest.relics(v)+((R,0),) and w[14]==v[14] and w[5:10]==(20,4,0,6,0),'Wrong linked treasure')
            self.rows=remaining;self.selecting=True
        else:
            j,i=self.provider.backend._tornado_slots[a-110];src=self.core._current
            self.core.step(110+i,frame_id=src.frame_id,action_version=src.action_version)
            self.p=self.provider.peek();w=self.p.base
            require([k for k,c in enumerate(observer().deck(self.provider.backend._env)) if c[3]]==[j]
                    and chest.physical(self.provider,self.p)==self.rows and chest.relics(w)==chest.relics(v),'Wrong physical power bottled')
            self.selecting=False
        require(before.step_count+1==self.p.step_count and v[:6]==w[:6] and v[12:23]==w[12:23] and chest.deck(v)==chest.deck(w),
                'Power selection changed other resources')
        self.active=True;self._publish();return self.view

class TornadoMixin:
    def _capture(self,source):
        before=self._prior;owner=self._reward;f=super()._capture(source)
        if isinstance(owner,Tornado) and owner.active and owner.selecting and source.state.vector[6:10]==(4,0,6,0):
            view=owner.frame().policy
            if self._provider.peek()!=owner.p:return f
            v=list(f.state.vector);v[:1761]=view.base1761;self._reward=owner
            self._current=replace(f,page=PAGE,state=replace(f.state,vector=tuple(v)),supported_actions=view.mask189,
                                  policy_mask=view.mask189 if not view.unknown_actions else None,
                                  action_gaps=('unverified_belt_on_power_grid',) if view.unknown_actions else ())
            return self._current
        if f.page!='REWARD_UNVERIFIED' or self._reward is not None or not chest.opened(before,source):return f
        try:self._reward=Tornado(self._provider,self._delegate)
        except Unsupported:return f
        return super()._capture(source)
def project(f,engine):
    v=f.state.vector
    if set(v[32:112:2])&BOTTLES!={R}:return f
    cards=current_deck(engine)
    if len(cards)!=v[22] or any(c[:2]!=v[706+2*j:708+2*j] for j,c in enumerate(cards)):return f
    b=list(v);pos=[j for j,c in enumerate(cards) if c[3]]
    if len(pos)==1 and CARD_TYPES[str(cards[pos[0]][0]-1)]=='POWER':b[3114:3118]=(2,0,0,pos[0]+1)
    if f.page==PAGE:
        slots=engine._source._tornado_slots;b[2683:2748]=[2,*[203+j for j,i in slots],*[0]*(64-len(slots))]
    return replace(f,state=replace(f.state,vector=tuple(b)))
