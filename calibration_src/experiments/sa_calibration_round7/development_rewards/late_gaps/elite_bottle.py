"""Select the physical permanent card matching a bottled relic obtained after an elite."""
from dataclasses import replace
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Frame,RewardView,require,Unsupported
from silent_env.canonical_choices import ActionBinding
from ...bottled_treasure import session as bottle
from ...elite_claims import session as elites
from ..encounters import session as room
from ...event_results import session as game

PAGES={typ:'ELITE_BOTTLE_'+typ for typ in bottle.IDS.values()}
class Bottled(elites.Elite):
    def __init__(self,provider,core):
        self.selecting=False
        super().__init__(provider,core)
        drops=[r[1] for r in self.rows if r[0]==2]
        require(len(drops)==1 and drops[0] in bottle.IDS and drops[0] not in dict(game.relics(self.p.base)),'Wrong bottled relic')
        self.item=drops[0]
        self.page=PAGES[bottle.IDS[self.item]]
    def _read(self):return room.physical(self.provider,self.p)
    def _publish(self):
        if not self.selecting:return super()._publish()
        rows=self.provider.backend._elite_bottle_slots
        require(rows,'No bound powers')
        v=list(self.p.base);v[322:706]=[0]*384;self._actions={};unk=[]
        for i,(pos,j) in enumerate(rows):
            v[322+6*i:328+6*i]=self.p.base[322+6*j:328+6*j]
            self._actions[110+i]=('choose',81+j)
        bindings={(b.policy_id,b.simulator_id) for b in self.core._current.action_bindings}
        for i,p in enumerate(v[17:17+int(v[16])]):
            if not p:continue
            if (105+i,75+i) in bindings and self.p.mask146[75+i]:self._actions[105+i]=('drop',75+i)
            else:unk.append(105+i)
            if p in bottle.chest.belt.OUTSIDE:unk.append(70+i)
        self.token=uuid4().hex;self.view=Frame(self.token,RewardView(tuple(v),tuple(i in self._actions for i in range(189)),self.page,tuple(unk)))
    def step(self,a,*,token):
        if not self.selecting and a!=self.relic_control:return super().step(a,token=token)
        require(self.active and token==self.token and self.p==self.provider.peek() and a in self._actions,'Expired bottled power')
        before=self.p;v=before.base;self.active=False;env=self.provider.backend._env;old=bottle.observer().deck(env)
        if not self.selecting:
            _,j=self.choices[a];self.rows=self.rows.copy();self.rows.pop(j)
            self.p=self.provider.step(81+j);w=self.p.base
            require(w[6:10]==(4,0,4,0) and w[26:29]==(7,1,0) and game.relics(w)==game.relics(v)+((self.item,0),)
                    and old==bottle.observer().deck(env) and w[12:23]==v[12:23],'Elite bottle did not open the original picker')
            self.selecting=True
        else:
            op,eid=self._actions[a];f=self.core._current
            if op=='drop':
                self.core.step(a,frame_id=f.frame_id,action_version=f.action_version);self.p=self.provider.peek();w=self.p.base
                want=list(v);want[17+a-105]=0
                require(w==tuple(want) and bottle.observer().deck(env)==old,'Discard changed the pending bottle')
            else:
                pos,j=self.provider.backend._elite_bottle_slots[a-110]
                require(eid==81+j,'Changed physical power')
                self.core.step(110+j,frame_id=f.frame_id,action_version=f.action_version);self.p=self.provider.peek();w=self.p.base
                expect=list(old);expect[pos]=(*expect[pos][:3],True)
                require(list(bottle.observer().deck(env))==expect and self._read()==self.rows and w[12:23]==v[12:23],
                        'Wrong card bottled or missing elite rewards')
                self.selecting=False
            require(game.relics(v)==game.relics(w),'Another relic or counter changed')
        require(self.p.step_count==before.step_count+1 and w[:6]==v[:6] and game.deck(v)==game.deck(w),'Unrelated assets changed')
        self.active=True;self._publish();return self.view

def install(engine):
    src=engine._source;raw_capture=src._capture
    def raw():
        f=raw_capture();v=f.raw_base;src._elite_bottle_slots=()
        if v[5:10]!=(20,4,0,4,0) or v[26:29]!=(7,1,0) or not set(bottle.IDS).intersection(v[32:112:2]) or f.packet_sha256!=f.choice_metadata['packet_sha256']:return f
        slots=bottle.bound_grid(src._env);rs=f.choice_metadata['choices'];deck=bottle.observer().deck(src._env)
        if not slots or len(slots)!=len(rs):return f
        existing={b.simulator_id:b.policy_id for b in f.bindings if 81<=b.simulator_id<=144}
        for pos,j in slots:
            d=rs[j]
            if (not d['legal'] or not d['described'] or not f.backend_mask[81+j]
                    or (d['slot'],d['sim_action'],d['kind_name'])!=(j,81+j,'CARD') or d['parameters'][:2]!=deck[pos][:2]
                    or d['source_ref']['container']!='gc.info.toSelectCards.public_grid' or existing.get(81+j,110+j)!=110+j):return f
        src._elite_bottle_slots=slots
        links=tuple(ActionBinding(110+j,81+j,'elite_bottled_card',j) for _,j in slots if 81+j not in existing)
        if links:src._current=replace(f,bindings=f.bindings+links)
        return src._current
    src._capture=raw
    inner=engine._inner;owner=inner.delegate;original=owner._capture;sync=inner._sync
    def capture(source):
        before=owner._prior;reward=owner._reward
        f=original(source)
        if (isinstance(reward,Bottled) and reward.active and reward.selecting and source.state.vector[6:10]==(4,0,4,0)
                and reward.p==owner._provider.peek()):
            view=reward.frame().policy;v=list(f.state.vector);v[:1761]=view.base1761;owner._reward=reward
            owner._current=replace(f,page=reward.page,state=replace(f.state,vector=tuple(v)),supported_actions=view.mask189,
                                   policy_mask=None if view.unknown_actions else view.mask189,action_gaps=('elite_bottle_inventory',) if view.unknown_actions else ())
            return owner._current
        if not before or before.engine_steps+1!=source.engine_steps or f.page!='REWARD_UNVERIFIED' or owner._reward is not None:return f
        v,w=before.state.vector,source.state.vector
        if (v[6:10]!=(9,1,4,0) or w[6:10]!=(2,0,4,0) or not w[0] or v[3:6]!=w[3:6] or game.deck(v)!=game.deck(w)
                or list(dict(game.relics(v)))!=list(dict(game.relics(w))) or not room.enemy_receipt(src._env,source.engine_steps)):return f
        try:owner._reward=Bottled(owner._provider,owner._delegate)
        except Unsupported:return f
        return original(source)
    owner._capture=capture
    def synchronize(f):
        result=sync(f)
        if f.page in PAGES.values() and result.page=='GRID_UNVERIFIED' and src._elite_bottle_slots and inner._page is None and f is owner._current and result.engine_steps==f.engine_steps:
            inner._current=replace(result,page=f.page,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=f.action_gaps)
            return inner._current
        return result
    inner._sync=synchronize;return engine

def project(f,e):
    f=elites.project(f,e);v=f.state.vector
    held={bottle.IDS[r] for r in v[32:112:2] if r in bottle.IDS}
    if not held:return f
    cards=bottle.observer().deck(e._source._env)
    if len(cards)!=int(v[22]) or any(c[:2]!=v[706+2*i:708+2*i] for i,c in enumerate(cards)):return f
    flags=[(bottle.CARD_TYPES[str(c[0]-1)],i+1) for i,c in enumerate(cards) if c[3]]
    x=list(v)
    if len(flags)==len(held) and set(k for k,i in flags)==held:
        slots=dict(flags);x[3114:3118]=[2,*[slots.get(k,0) for k in ('ATTACK','SKILL','POWER')]]
    if f.page in PAGES.values():
        slots=e._source._elite_bottle_slots
        if not slots:return f
        x[2683:2748]=[2,*[203+i for i,_ in slots],*[0]*(64-len(slots))]
    return replace(f,state=replace(f.state,vector=tuple(x)))
