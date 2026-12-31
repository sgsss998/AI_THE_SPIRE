"""Pay for Cauldron, keep the actual bottle order, and support both ways out of the reward."""
from dataclasses import replace
from numbers import Integral
from experiments.hand_binding_v3.model_env import _model_frame
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from . import instant, gift_purchase
from ...ordinary_pairs.reward_inventory import session as belt
from ...ordinary_pairs.reward_inventory.map_return import session as navigation
from ...late_shops.typed_gifts import session as typed

store=instant.store
POT=typed.bottles.POT
PARTIES=tuple(frozenset(map(instant.K,names)) for names in (
    ('TINY_HOUSE','REGAL_PILLOW','MERCURY_HOURGLASS','ORICHALCUM','CALIPERS','SOZU','RED_MASK'),
    ('BUSTED_CROWN','BLOOD_VIAL','SUNDIAL','CURSED_KEY'),('VELVET_CHOKER','SINGING_BOWL','OLD_COIN'),
    ('RING_OF_THE_SNAKE','POTION_BELT','MAW_BANK')))
OP='original_registered_cauldron_purchase'

class Bottles(belt.MerchantBelt):
    def step(self,action,*,token):
        op,j=self.choices.get(action,(None,None))
        if op!='potion' or store.stock.SOZU not in dict(store.stock.relics(self.p.base)):
            return super().step(action,token=token)
        typed.bundles.require(self.active and self.token==token and self.provider.peek()==self.p,'Expired Sozu reward')
        old=self.p;prior=self.rows
        self.active=False;self.p=self.provider.step(81+j)
        typed.bundles.require(self.p.step_count==old.step_count+1 and self.p.base[:26]==old.base[:26]
            and self.p.base[32:112]==old.base[32:112] and store.stock.deck(self.p.base)==store.stock.deck(old.base),
            'Picking the Sozu reward changed a player asset')
        self.rows=self._read()
        typed.bundles.require(self.rows==prior[:j]+prior[j+1:],'Sozu removed the wrong potion')
        self.active=True;self._publish();return self.frame()

def current(engine):
    obj=engine._inner.delegate._reward
    return obj if isinstance(obj,Bottles) and obj.active and obj.p==obj.provider.peek() else None

def install_map(engine):
    previous=engine.step
    def publish(f):
        if f.page=='COMBAT_REWARD' and current(engine):
            f=navigation.buttons(f,(171,),())
            engine._current=f
        return f
    def advance(action,*,frame_id,action_version):
        with engine._lock:
            f=engine._current
            reward=current(engine) if f and f.page=='COMBAT_REWARD' else None
            if not (reward and isinstance(action,Integral) and not isinstance(action,bool) and action==171):
                return publish(previous(action,frame_id=frame_id,action_version=action_version))
            if f.frame_id!=frame_id or engine._source._current is not engine._raw:
                raise StaleFrameError('The Cauldron rewards changed')
            if action_version!=f.action_version or not f.supported_actions[171]:
                raise InterfaceMismatch('Cannot open the map from this reward')
            env=engine._source._env
            ids=tuple(navigation.physical().bottles(env))
            assert ids==tuple(int(x[1]) for x in reward._read() if x[0]==3)
            old=engine._raw.raw_base
            navigation.physical().flip(env,f.engine_steps,True,ids)
            raw=engine._source._capture()
            assert raw.raw_base[:6]==old[:6] and raw.raw_base[10:26]==old[10:26] and raw.raw_base[32:112]==old[32:112]
            assert store.stock.deck(raw.raw_base)==store.stock.deck(old)
            inner=engine._inner;core=inner._core;owner=inner.delegate
            core._current=getattr(core,'project_captured',_model_frame)(raw)
            owner._reward=None
            engine._retail_cauldron_return=(env,old[3:6]+old[10:12],reward,ids)
            restored=inner._sync(owner._capture(core._current))
            engine._sync(engine._publish_inner(restored),None)
            out=navigation.buttons(engine._current,(176,),());engine._current=out
            assert out.engine_steps==f.engine_steps+1 and out.state.vector[6]==5
            return out
    engine.step=advance

def install(engine):
    if getattr(engine,'_registered_cauldron_installed',False):return engine
    gift_purchase.install(engine,item=POT,parties=PARTIES,operation=OP,receipt=typed.receipt,
                          holder=Bottles,record_name='cauldron_purchases',contents_key='potions')
    install_map(engine)
    engine._registered_cauldron_installed=True
    return engine

def project(f,engine):
    box=current(engine)
    if not box or f.page!='COMBAT_REWARD' or set(f.action_gaps)-belt.GAPS:return f
    expected=set(box._actions)|{171}
    if box.frame().policy.unknown_actions or expected!={i for i,x in enumerate(f.supported_actions) if x}:return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())
