"""Keep the five separately claimable Orrery bundles and return to the merchant."""
from dataclasses import replace
from numbers import Integral
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.reward_ui_adapter.adapter import Frame,require
from experiments.public_shop.session import shop_rows,check
from silent_env.runtime import StaleFrameError
from silent_env.policy_actions import POLICY_VERSION
from ..special_loot.session import SpecialLoot,card_groups
from ..shop_range import session as base
from .kernel import reader

ORRERY=base.relic_id('ORRERY')
RING=base.relic_id('RING_OF_THE_SNAKE')
def card_rows(provider,p):
    b=p.base;r=provider.backend._current
    require(not p.event and p.step_count==r.engine_steps and r.raw_base==b and b[5:10]==(20,2,0,1,0)
        and r.packet_sha256==r.choice_metadata['packet_sha256'],'Different shop rewards')
    rows=[]
    for i,d in enumerate(r.choice_metadata['choices']):
        k=322+6*i;x=b[k:k+6];ref=d['source_ref']
        require(d['described'] and d['legal'] and d['slot']==ref['public_slot']==i and ref['container']=='displayed_reward_actions'
            and ref['base_offset']==k and d['sim_action']==81+i and d['parameters']==x[1:5] and d['kind']==x[0]
            and p.mask146[81+i] and x[4:]==(0,1),'Unbound shop card')
        if x[0]==1:
            c=d['card_identity']
            require(d['kind_name']=='CARD' and c['observation_id']==x[1] and c['native_id']==provider.backend._backend.CARD_IDS[int(x[1])-1]
                and x[2] in (0,1) and x[3] in range(5),'Unknown card or bundle')
        else:require(x==(6,0,0,0,0,1) and d['kind_name']=='SKIP','Unknown non-card reward')
        rows.append(x)
    require(rows[-1]==(6,0,0,0,0,1) and len(rows)<=16 and not any(b[322+6*len(rows):706]),'Extra reward')
    gs=card_groups(rows)
    require(gs==list(range(len(gs))) and all(sum(x[0]==1 and x[3]==g for x in rows)==3 for g in gs),'Missing card reward')
    return rows

class PhysicalGroups:
    def __init__(self,provider):self.base=provider
    def __getattr__(self,k):return getattr(self.base,k)
    def step(self,eid):
        p=self.base.peek();raw=self.backend._current;rows=raw.choice_metadata['choices']
        j=eid-81
        if (len(rows)!=16 or j not in range(15) or rows[j]['kind_name']!='CARD'):
            return self.base.step(eid)
        d=rows[j];x=p.base[322+j*6:328+j*6]
        require(d['legal'] and p.mask146[eid] and d['sim_action']==eid and x[3]==j//3
                and d['parameters']==x[1:5] and d['source_ref']['container']=='displayed_reward_actions',
                'Stale physical card choice')
        reader().claim_one_of_five(self.backend._env,j//3,j%3)
        source=self.backend._capture()
        self.delegate._current=getattr(self.delegate,'project_captured',_model_frame)(source)
        return self.peek()

class Orrery(SpecialLoot):
    def __init__(self,provider,core):
        self.provider=PhysicalGroups(provider);self.core=core;self.p=provider.peek();self.rows=self._read()
        require(card_groups(self.rows)==list(range(5)),'Expected all five original bundles')
        self.bundle=None;self.memory=set();self.active=True;self._publish()
        reader().retain_merchant(provider.backend._env)
    def _read(self):return card_rows(self.provider,self.p)
    def _publish(self):
        super()._publish()
        if self.bundle is not None:return
        _,eid=self._actions.pop(171)
        self._actions[176]=('shop_return',eid);self.choices[176]=self.choices.pop(171)
        mask=tuple(i in self._actions for i in range(189))
        self.view=Frame(self.token,replace(self.view.policy,mask189=mask))
    def step(self,aid,*,token):
        if aid!=176:return super().step(aid,token=token)
        require(self.active and self.token==token and self.bundle is None and self.provider.peek()==self.p,'Stale shop reward')
        _,eid=self._actions[aid];self.active=False
        pre=self.p;self.p=self.provider.step(eid);v,w=pre.base,self.p.base
        require(self.p.step_count==pre.step_count+1 and w[5:10]==(20,8,0,1,0) and v[:6]==w[:6]
            and v[16:26]==w[16:26] and base.relics(v)==base.relics(w) and base.deck(v)==base.deck(w),
            'Returning lost the merchant or changed an asset')
        # Ordinary reward exit enforces a map transition. The shop now owns the next capture.
        return None

def purchase(before,w,slot):
    ref=before[322+slot*6:328+slot*6]
    return (ref[0:2]==(2,ORRERY) and before[:2]==w[:2] and w[2]==before[2]-ref[3] and before[3:6]==w[3:6]
        and w[5:10]==(20,2,0,1,0) and w[16:23]==before[16:23] and base.deck(w)==base.deck(before)
        and base.relics(w)==base.relics(before)+((ORRERY,0),))

def install(engine):
    inner=engine._inner;owner=inner.delegate;source=inner._core._session
    shelf,old_step,old_capture=inner._shelf,inner.step,owner._capture
    awaiting=None
    def capture(packet):
        nonlocal awaiting
        if awaiting is not None and packet.state.vector[6]==2 and owner._reward is None:
            v,slot=awaiting
            check(purchase(v,packet.state.vector,slot),'Orrery price, relic or inventory disagrees')
            owner._reward=Orrery(owner._provider,owner._delegate);awaiting=None
        return old_capture(packet)
    owner._capture=capture
    def show():
        f=shelf();raw=source._current;v=inner._parent.state.vector
        if (v[4:10]!=(1,20,8,0,1,0) or set(dict(base.relics(v)))!={RING} or not 0<v[22]<=90
            or raw.engine_steps!=f.engine_steps or raw.packet_sha256!=raw.choice_metadata.get('packet_sha256')):return f
        rows=shop_rows(v)
        for j,(slot,row) in enumerate(rows):
            if row[:2]!=(2,ORRERY) or not row[5] or not raw.backend_mask[81+slot]:continue
            d=raw.choice_metadata['choices'][slot]
            if (d['slot']!=slot or d['sim_action']!=81+slot or not d['described'] or not d['legal']
                or d['source_ref']['container']!='displayed_shop_slots' or d['parameters']!=row[1:5]):continue
            if not any(b.operation=='shop_internal_slot' and b.choice_row==slot and b.simulator_id==81+slot for b in raw.bindings):continue
            inner._commands[110+j]=('r7_orrery',slot)
            rights={178}|{110+i for i,(_,x) in enumerate(rows) if x[5]}
            for i,pot in enumerate(v[17:17+int(v[16])]):
                if pot:rights.add(105+i)
                if pot in base.OUTSIDE:rights.add(70+i)
            mask=tuple(i in inner._commands for i in range(len(f.supported_actions)))
            ok=set(inner._commands)==rights
            inner._current=replace(f,supported_actions=mask,policy_mask=mask if ok else None,action_gaps=() if ok else (base.GAP,))
            return inner._current
        return f
    inner._shelf=show
    def step(a,*,frame_id,action_version):
        nonlocal awaiting
        with inner._lock:
            op=inner._commands.get(a) if isinstance(a,Integral) and not isinstance(a,bool) else None
            if not isinstance(op,tuple) or op[0]!='r7_orrery':return old_step(a,frame_id=frame_id,action_version=action_version)
            f=inner._current
            if f is None or f.frame_id!=frame_id or owner._current is not inner._parent:raise StaleFrameError('Item already sold')
            check(action_version==POLICY_VERSION,'Expected current shop input')
            owner._provider.peek();awaiting=inner._parent.state.vector,op[1]
            try:
                after=inner._execute(op[1]);check(isinstance(owner._reward,Orrery) and after.page=='COMBAT_REWARD','Orrery was not delivered')
                return inner._sync(after)
            finally:awaiting=None
    inner.step=step
    return engine

def project(f,engine):
    if f.page not in ('CARD_REWARD','COMBAT_REWARD'):return f
    box=engine._inner.delegate._reward
    if not isinstance(box,Orrery) or not box.active or box.view.policy.unknown_actions:return f
    inner=engine._inner._current
    if (inner is not None and inner.page==f.page and inner.engine_steps==f.engine_steps and set(box._actions)=={i for i,x in enumerate(f.supported_actions) if x}
        and set(f.action_gaps)<= {'native_reward_legal_oracle_partial','inventory_or_claim_actions_unverified'}):
        return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
