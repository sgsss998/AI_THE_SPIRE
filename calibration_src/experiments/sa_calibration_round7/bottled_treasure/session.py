"""Match a chest's menu to the original master-deck card type and current physical positions."""
from dataclasses import replace
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import require,Unsupported,Frame,RewardView
from silent_env.canonical_choices import ActionBinding
from ..linked_loot.bottle import observer,witness
from ..shop_extra.session import CARD_TYPES
from ..treasure_claims import session as chest

IDS={chest.relic_id('BOTTLED_'+n):typ for n,typ in (('FLAME','ATTACK'),('LIGHTNING','SKILL'),('TORNADO','POWER'))}
PAGE='TREASURE_BOTTLED_CARD'
def bound_grid(env):
    cards=observer().deck(env);v=tuple(env.observe());held=set(v[32:112:2])&set(IDS)
    flags=[i for i,c in enumerate(cards) if c[3]]
    current=[CARD_TYPES[str(cards[i][0]-1)] for i in flags]
    waiting={IDS[k] for k in held}-set(current)
    if len(waiting)!=1 or len(current)!=len(set(current)):return ()
    typ=waiting.pop();allowed=[i for i,c in enumerate(cards) if CARD_TYPES[str(c[0]-1)]==typ and not c[3]]
    m=witness().describe(env);rows=m['rows']
    if (not m['active'] or m['task']!=7 or m['required']!=1 or m['selected'] or m['steps']!=env.steps
            or len(allowed)!=len(rows) or not 0<len(rows)<=60):return ()
    if any(i not in allowed or cards[i][:2]!=(cid+1,n) for cid,n,i in rows):return ()
    return tuple(sorted(((i,j) for j,(_,_,i) in enumerate(rows)),reverse=True)) if sorted(i for _,_,i in rows)==allowed else ()

def install(engine):
    src=engine._source;old=src._capture
    def capture():
        f=old();v=f.raw_base;src._treasure_bottle_rows=()
        if (v[5:10]!=(20,4,0,6,0) or v[26:29]!=(7,1,0) or f.packet_sha256!=f.choice_metadata['packet_sha256']
                or not set(v[32:112:2])&set(IDS)):return f
        slots=bound_grid(src._env);raw=f.choice_metadata['choices'];deck=observer().deck(src._env)
        if not slots or len(raw)!=len(slots):return f
        for p,i in slots:
            m=raw[i]
            if (not m['legal'] or not m['described'] or not f.backend_mask[81+i] or (m['slot'],m['sim_action'],m['kind_name'])!=(i,81+i,'CARD')
                    or m['parameters'][:2]!=deck[p][:2] or m['source_ref']['container']!='gc.info.toSelectCards.public_grid'):return f
        existing={b.simulator_id:b.policy_id for b in f.bindings if 81<=b.simulator_id<=144}
        if any(existing.get(81+i,110+i)!=110+i for p,i in slots):return f
        src._treasure_bottle_rows=slots
        links=tuple(ActionBinding(110+i,81+i,'treasure_bottle_card',i) for p,i in slots if 81+i not in existing)
        if links:src._current=replace(f,bindings=f.bindings+links)
        return src._current
    src._capture=capture
    shell=engine._inner;prev=shell._sync
    def sync(f):
        result=prev(f)
        if (f.page==PAGE and result.page=='GRID_UNVERIFIED' and src._treasure_bottle_rows and shell._page is None and
                f is shell.delegate._current and result.engine_steps==f.engine_steps):
            shell._current=replace(result,page=PAGE,supported_actions=f.supported_actions,policy_mask=f.policy_mask,action_gaps=f.action_gaps)
            return shell._current
        return result
    shell._sync=sync;return engine

class Bottle(chest.Treasure):
    def __init__(self,provider,core):
        self.provider,self.core,self.p=provider,core,provider.peek();self.rows=chest.physical(provider,self.p)
        self.item=next((i for k,i in self.rows if k==2),0)
        require(self.item in IDS and self.item not in dict(chest.relics(self.p.base)),'Unknown bottle')
        self.active=True;self.selecting=False;self._publish()
    def _publish(self):
        if not self.selecting:
            super()._publish()
            if (2,self.item) in self.rows:
                j=self.rows.index((2,self.item));a=110+j;trial=self.provider.backend._env.clone()
                if trial.is_valid(81+j) and trial.step(81+j) and bound_grid(trial):
                    self._actions[a]=('open',81+j);ui=self.view.policy
                    self.view=Frame(self.token,replace(ui,mask189=tuple(i in self._actions for i in range(189)),unknown_actions=tuple(i for i in ui.unknown_actions if i!=a)))
            return
        slots=self.provider.backend._treasure_bottle_rows;require(bool(slots),'Missing physical bottle grid')
        v=list(self.p.base);v[322:706]=[0]*384;self._actions={};missing=[]
        for j,(pos,i) in enumerate(slots):
            v[322+6*j:328+6*j]=self.p.base[322+6*i:328+6*i];self._actions[110+j]=('card',81+i)
        for j,p in enumerate(v[17:17+int(v[16])]):
            if not p:continue
            if any((b.policy_id,b.simulator_id)==(105+j,75+j) for b in self.core._current.action_bindings) and self.p.mask146[75+j]:self._actions[105+j]=('drop',75+j)
            else:missing.append(105+j)
            if p in chest.belt.OUTSIDE:missing.append(70+j)
        self.token=uuid4().hex;self.view=Frame(self.token,RewardView(tuple(v),tuple(i in self._actions for i in range(189)),PAGE,tuple(missing)))
    def step(self,a,*,token):
        op,eid=self._actions.get(a,(None,None))
        if op not in ('open','card','drop'):return super().step(a,token=token)
        require(self.active and token==self.token and self.provider.peek()==self.p,'Expired bottle selection')
        before=self.p;v=before.base;env=self.provider.backend._env;old=observer().deck(env);self.active=False
        if op=='open':
            self.p=self.provider.step(eid);w=self.p.base
            require(chest.relics(w)==chest.relics(v)+((self.item,0),) and w[14]==v[14] and w[6:10]==(4,0,6,0) and old==observer().deck(env),'Bottle or key changed incorrectly')
            self.rows=[q for q in self.rows if q[0] not in (2,5)];self.selecting=True
        else:
            source=self.core._current
            if op=='card':
                pos,i=self.provider.backend._treasure_bottle_rows[a-110]
                self.core.step(110+i,frame_id=source.frame_id,action_version=source.action_version)
                self.p=self.provider.peek();w=self.p.base
                expected=list(old);expected[pos]=(*expected[pos][:3],True)
                require(list(observer().deck(env))==expected and chest.physical(self.provider,self.p)==self.rows,'Wrong physical card bottled')
                self.selecting=False
            else:
                self.core.step(a,frame_id=source.frame_id,action_version=source.action_version);self.p=self.provider.peek();w=self.p.base
                want=list(v);want[17+a-105]=0
                require(w==tuple(want) and observer().deck(env)==old,'Discard changed the pending physical selection')
            require(chest.relics(v)==chest.relics(w),'Changed other carried relics')
        require(self.p.step_count==before.step_count+1 and w[:6]==v[:6] and (op=='drop' or v[12:23]==w[12:23])
                and chest.deck(v)==chest.deck(w),'Wrong balance, event, or master deck')
        self.active=True;self._publish();return self.view

class BottleMixin:
    def _capture(self,source):
        before=self._prior;owner=self._reward;f=super()._capture(source)
        if isinstance(owner,Bottle) and owner.active and owner.selecting and source.state.vector[6:10]==(4,0,6,0) and self._provider.peek()==owner.p:
            v=list(f.state.vector);view=owner.frame().policy;v[:1761]=view.base1761;self._reward=owner
            self._current=replace(f,page=PAGE,state=replace(f.state,vector=tuple(v)),supported_actions=view.mask189,
                                  policy_mask=None if view.unknown_actions else view.mask189,action_gaps=('treasure_bottle_potion',) if view.unknown_actions else ())
            return self._current
        if f.page!='REWARD_UNVERIFIED' or self._reward is not None or not chest.opened(before,source):return f
        try:self._reward=Bottle(self._provider,self._delegate)
        except Unsupported:return f
        return super()._capture(source)

def project(f,e):
    f=chest.project(f,e)
    v=f.state.vector;held={IDS[r] for r in v[32:112:2] if r in IDS}
    if f.page!=PAGE and len(held)<2:return f
    cards=observer().deck(e._source._env)
    if len(cards)!=v[22] or any(c[:2]!=v[706+2*i:708+2*i] for i,c in enumerate(cards)):return f
    vals=list(v);flags=[(CARD_TYPES[str(c[0]-1)],i+1) for i,c in enumerate(cards) if c[3]]
    if {typ for typ,j in flags}==held and len(flags)==len(held):
        positions=dict(flags);vals[3114:3118]=[2,*[positions.get(t,0) for t in ('ATTACK','SKILL','POWER')]]
    if f.page==PAGE:
        rows=e._source._treasure_bottle_rows
        if not rows:return f
        vals[2683:2748]=[2,*[203+j for j,i in rows],*[0]*(64-len(rows))]
    return replace(f,state=replace(f.state,vector=tuple(vals)))
