"""Consume Entropic Brew while keeping the physical reward row bound to its sapphire key."""
from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace
from uuid import uuid4
from experiments.reward_ui_adapter.adapter import Frame, require
from ....opening_inventory import version
from ....development_rewards.encounters import chests
from ....bonfire_offerings import Session as BaseSession
from ....reward_family.belt_survey import permissions
from ....reward_family.ordinary_belt import unchanged_rewards
from ....shop_range.followup import effects
from .. import audit

TAG='+r7-entropic-brew-at-linked-chest-v1'
SOURCES=('ordinary_pairs/reward_inventory/chest/adapter.py','ordinary_pairs/reward_inventory/audit.py',
         'development_rewards/encounters/chests.py','reward_family/ordinary_belt.py','shop_range/followup/effects.py',
         'shop_range/followup/ORIGINAL.json','shop_range/followup/physical.cpp')


class ChestBelt(chests.Chest):
    def __init__(self,delegate):
        self.delegate=delegate
        self.generation=uuid4().hex

    def __getattr__(self,name):
        return getattr(self.delegate,name)

    def extra(self):
        d=self.delegate;raw=d.provider.peek();v=raw.base
        if not d.active or d.p!=raw or chests.physical(d.provider,raw)!=d.rows:return {}
        env=d.provider.backend._env;initial=effects.reader().streams(env)[0]
        bound={(b.policy_id,b.simulator_id) for b in d.core._current.action_bindings}
        result={}
        for j,wire in enumerate(v[17:17+int(v[16])]):
            aid,eid=70+j,50+5*j
            if wire!=effects.BREW or (aid,eid) not in bound or not raw.mask146[eid]:continue
            test=env.clone()
            if not test.is_valid(eid) or not test.step(eid):continue
            after=tuple(test.observe())
            if (unchanged_rewards(v,after,j) and effects.check_brew(v,after,j,initial,effects.reader().streams(test)[0])):
                result[aid]=('brew',eid)
        return result

    @property
    def _actions(self):
        return self.delegate._actions | self.extra()

    def frame(self):
        original=self.delegate.frame();extra=self.extra();p=original.policy
        return Frame((self.generation,original.token),replace(p,mask189=tuple(bit or i in extra for i,bit in enumerate(p.mask189)),
                              unknown_actions=tuple(i for i in p.unknown_actions if i not in extra)))

    def step(self,a,*,token):
        d=self.delegate;old=d.frame()
        require(token==(self.generation,old.token) and d.active and d.provider.peek()==d.p,'Expired treasure or bottle')
        if a not in self.extra():
            delegated=d.step(a,token=old.token)
            return self.frame() if isinstance(delegated,Frame) else delegated
        before=d.p;env=d.provider.backend._env;initial=effects.reader().streams(env)[0];slot=a-70
        d.active=False
        core=d.core;source=core._current
        core.step(a,frame_id=source.frame_id,action_version=source.action_version)
        after=d.provider.peek();v,w=before.base,after.base
        require(after.step_count==before.step_count+1 and effects.check_brew(v,w,slot,initial,effects.reader().streams(env)[0])
                and unchanged_rewards(v,w,slot) and chests.physical(d.provider,after)==d.rows,'The chest or linked item changed while drinking')
        d.p=after;d.active=True;d._publish();self.generation=uuid4().hex
        return self.frame()


def install(e):
    if getattr(e,'_has_chest_brew',False):return e
    setup=e._inner.delegate;orig=setup._capture
    def capture(source):
        f=orig(source);old=setup._reward
        if f.page=='COMBAT_REWARD' and type(old) is chests.Chest and effects.BREW in source.state.vector[17:22]:
            setup._reward=ChestBelt(old)
            return orig(source)
        return f
    setup._capture=capture;e._has_chest_brew=True
    return e


def project(e,f):
    layer=e._inner.delegate._reward
    if not isinstance(layer,ChestBelt) or f.page!='COMBAT_REWARD':return f
    required=permissions(f);public={i for i,b in enumerate(f.supported_actions) if b}
    d=layer.delegate
    if (required!=public or set(layer._actions)!=public or layer.frame().policy.unknown_actions or d.p!=d.provider.peek()
            or d.p.step_count!=f.engine_steps or d.rows!=chests.physical(d.provider,d.p) or set(f.action_gaps)-{'native_reward_legal_oracle_partial','inventory_or_claim_actions_unverified'}):return f
    return replace(f,policy_mask=f.supported_actions,action_gaps=())


class Public(BaseSession):
    def project(self,f):
        f=project(self.engine,f);return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))


def wrap(parent):
    def make_engine(**kw):return install(parent.make_engine(**kw))
    def make_session(engine=None):
        e=make_engine() if engine is None else install(engine)
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    return SimpleNamespace(__name__=parent.__name__+'.chest_brew',__file__=__file__,make_engine=make_engine,make_session=make_session,
                           interface_signature=signature,checks=audit.extend(parent.checks))
