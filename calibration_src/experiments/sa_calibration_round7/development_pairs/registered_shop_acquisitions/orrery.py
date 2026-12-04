"""Pay for an Orrery, inspect its five bundles and claim one exact card at a time."""
from dataclasses import replace
from functools import lru_cache
from numbers import Integral
from tempfile import TemporaryDirectory

from experiments.hand_binding_v3.model_env import _model_frame
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from . import gift_purchase as payment, instant
from ...shop_orrery import session as stock
from ...ordinary_pairs.reward_inventory.map_return.session import buttons
from ...ordinary_pairs.reward_inventory.session import GAPS

ITEM=stock.ORRERY
FISH=instant.K('CERAMIC_FISH')
PARTIES=tuple(frozenset(map(instant.K,items)) for items in (
    ('BUSTED_CROWN',),
    ('RING_OF_THE_SNAKE','TINY_CHEST','MATRYOSHKA','AKABEKO','PEN_NIB','CERAMIC_FISH','MOLTEN_EGG','SLAVERS_COLLAR','MEAL_TICKET','SHURIKEN')))
OP='verified_registered_orrery'
# The final 16 of the 64 displayed-choice records store remembered offers on a shop map.
MEMORY_OFFSET=322+48*6

@lru_cache
def physical():
    with TemporaryDirectory() as tmp:
        return instant.build(tmp,instant.HERE/'orrery_physical.cpp','_r7_registered_orrery_cards')

def groups(env):
    return tuple(tuple(tuple(c) for c in bundle) for bundle in physical().groups(env))

def choices(contents):
    return [(1,k,u,j,0,1) for j,g in enumerate(contents) for k,u in g]+[(6,0,0,0,0,1)]

def receipt(env,before,slot,potion_rng):
    after=tuple(env.observe())
    if not stock.purchase(before,after,slot):return None
    contents=groups(env)
    if len(contents)!=5:return None
    flat=tuple(q for x in choices(contents) for q in x)
    if after[322:322+len(flat)]!=flat or any(after[322+len(flat):706]):return None
    if instant.effects.reader().streams(env)[0]!=potion_rng:return None
    return contents,flat,tuple(stock.reader().random_state(env))

class Cards(stock.Orrery):
    def __init__(self,provider,core,expected):
        self.provider=provider;self.core=core;self.p=provider.peek()
        assert groups(provider.backend._env)==expected and len(expected)==5
        self.rows=self._read();self.bundle=None;self.memory=set();self.active=True
        self._publish()
        stock.reader().retain_merchant(provider.backend._env)

    def _read(self):
        p=self.p;raw=self.provider.backend._current;v=p.base
        assert p.step_count==raw.engine_steps and raw.raw_base==v and v[5:10]==(20,2,0,1,0)
        assert raw.packet_sha256==raw.choice_metadata['packet_sha256'] and not p.event
        rows=choices(groups(self.provider.backend._env))
        assert len(rows)==len(raw.choice_metadata['choices']) and not any(v[322+6*len(rows):706])
        for i,(x,d) in enumerate(zip(rows,raw.choice_metadata['choices'],strict=True)):
            start=322+6*i;ref=d['source_ref']
            assert x==v[start:start+6] and ref['public_slot']==d['slot']==i and ref['base_offset']==start
            assert ref['container']=='displayed_reward_actions' and d['sim_action']==81+i
            assert d['described'] and d['legal'] and p.mask146[81+i] and d['parameters']==x[1:5] and d['kind']==x[0]
            if x[0]==1:
                ident=d['card_identity']
                assert d['kind_name']=='CARD' and ident['observation_id']==x[1] and ident['native_id']==self.provider.backend._backend.CARD_IDS[x[1]-1]
            else:assert d['kind_name']=='SKIP'
        return rows

    def step(self,aid,*,token):
        op,j=self.choices.get(aid,(None,None))
        if op!='card':return super().step(aid,token=token)
        assert self.active and self.token==token and self.p==self.provider.peek()
        v=self.p.base;environment=self.provider.backend._env
        original=groups(environment);row=self.rows[j];group=self.bundle
        within=j-sum(len(g) for g in original[:group])
        assert row[3]==group and original[group][within]==row[1:3]
        physical().claim(environment,self.p.step_count,group,within,original)
        raw=self.provider.backend._capture()
        self.core._current=getattr(self.core,'project_captured',_model_frame)(raw)
        old=self.p;self.p=self.provider.peek();w=self.p.base
        expected_gold=v[2]+9*(FISH in dict(instant.store.stock.relics(v)))
        assert w[:2]==v[:2] and w[2]==expected_gold and w[3:22]==v[3:22] and w[22]==v[22]+1
        assert w[23:26]==v[23:26] and w[32:112]==v[32:112]
        assert instant.store.stock.deck(w)==instant.store.stock.deck(v)+(row[1:3],)
        assert self.p.step_count==old.step_count+1 and groups(environment)==original[:group]+original[group+1:]
        self.bundle=None;self.memory={g-int(g>group) for g in self.memory if g!=group}
        self.rows=self._read();self._publish()
        return self.frame()

def holder(e):
    reward=e._inner.delegate._reward
    return reward if isinstance(reward,Cards) and reward.active and reward.p==reward.provider.peek() else None

def mark(e):
    saved=getattr(e,'_registered_orrery_map',None)
    if saved is not None:
        env,location,remembered,offers=saved
        v=e._raw.raw_base
        if env is e._source._env and v[6]==5 and v[3:6]+v[10:12]==location:
            if groups(env)!=offers:raise InterfaceMismatch('The remembered card bundles changed')
            return saved
        e._registered_orrery_map=None
    return None

def navigation(e):
    previous=e.step
    def decorate(f):
        box=holder(e) if f.page=='COMBAT_REWARD' else None
        if box is not None:f=buttons(f,(171,176),())
        elif not f.done and mark(e):f=buttons(f,(176,),())
        else:e._registered_orrery_map=None
        e._current=f
        return f

    def advance(action,*,frame_id,action_version):
        with e._lock:
            f=e._current;box=holder(e) if f and f.page=='COMBAT_REWARD' else None
            remembered=mark(e) if f else None
            valid=isinstance(action,Integral) and not isinstance(action,bool)
            opening=valid and action==171 and box is not None
            returning=valid and action==176 and remembered is not None
            if not (opening or returning):return decorate(previous(action,frame_id=frame_id,action_version=action_version))
            if f.frame_id!=frame_id or e._source._current is not e._raw:raise StaleFrameError('Orrery view expired')
            if action_version!=f.action_version or not f.supported_actions[action]:raise InterfaceMismatch('Unbound Orrery navigation')
            env=e._source._env;original=e._raw.raw_base;offers=groups(env);inner=e._inner;owner=inner.delegate
            physical().flip(env,f.engine_steps,opening,offers)
            raw=e._source._capture();v=raw.raw_base
            assert v[:6]==original[:6] and v[10:26]==original[10:26] and v[32:112]==original[32:112] and instant.store.stock.deck(v)==instant.store.stock.deck(original)
            core=inner._core;core._current=getattr(core,'project_captured',_model_frame)(raw)
            if opening:
                owner._reward=None;e._registered_orrery_map=(env,v[3:6]+v[10:12],box,offers)
            else:
                box=remembered[2];owner._reward=box;box.p=box.provider.peek()
                box.rows=box._read();box._publish();e._registered_orrery_map=None
            restored=inner._sync(owner._capture(core._current))
            e._sync(e._publish_inner(restored),None)
            assert e._current.engine_steps==f.engine_steps+1 and e._current.state.vector[6]==(5 if opening else 2)
            return decorate(e._current)
    e.step=advance

def install(e):
    if getattr(e,'_registered_orrery_installed',False):return e
    payment.install(e,item=ITEM,parties=PARTIES,operation=OP,receipt=receipt,holder=Cards,
                    record_name='orrery_purchases',contents_key='card_groups')
    navigation(e);e._registered_orrery_installed=True
    return e

def project(f,e):
    saved=mark(e) if f.state.vector[6]==5 else None
    if saved:
        v=list(f.state.vector)
        if any(v[MEMORY_OFFSET:706]):raise InterfaceMismatch('Map occupies the Orrery memory coordinates')
        memory=[(15,0,0,0,1,0)]+[(1,k,u,g,1,0) for g,group in enumerate(saved[-1]) for k,u in group]
        data=tuple(x for row in memory for x in row)
        v[MEMORY_OFFSET:MEMORY_OFFSET+len(data)]=data
        return replace(f,state=replace(f.state,vector=tuple(v)))
    box=holder(e)
    if box and f.page in ('CARD_REWARD','COMBAT_REWARD') and not set(f.action_gaps)-GAPS and not box.frame().policy.unknown_actions:
        expected=set(box._actions)|({171} if f.page=='COMBAT_REWARD' else set())
        if expected=={i for i,x in enumerate(f.supported_actions) if x}:return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
