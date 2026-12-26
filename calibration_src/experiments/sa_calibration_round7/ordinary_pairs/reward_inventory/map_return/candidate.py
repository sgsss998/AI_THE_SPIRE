"""Six versioned coordinates distinguish a normal map from an original map over five unclaimed potions."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from types import SimpleNamespace
from ....bonfire_offerings import Session as BaseSession
from ....opening_inventory import HERE as R7
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from .. import candidate as bottles,session as merchant
from . import session

TAG='+r7-cauldron-reversible-map-s6-v1'
SOURCES=('ordinary_pairs/reward_inventory/map_return/candidate.py','ordinary_pairs/reward_inventory/map_return/session.py',
         'ordinary_pairs/reward_inventory/map_return/room.cpp','ordinary_pairs/reward_inventory/map_return/SCHEMA.json')


class Public(BaseSession):
    def project(self,f):
        e=self.engine;v=session.vector(e)
        if f.page=='COMBAT_REWARD' and session.installed_reward(e):
            projected=merchant.project(session.buttons(f,(176,),(171,)),e)
            f=session.buttons(projected,(171,),(176,))
        self.base_frame=f
        self.published=replace(f,state=replace(f.state,vector=f.state.vector+v,state_version=f.state.state_version+TAG),action_version=f.action_version+TAG)
        return self.published

    def step(self,action,*,frame_id,action_version,**kwargs):
        with self._lock:
            if self.published.frame_id!=frame_id:raise StaleFrameError('Expired Cauldron action')
            if action_version!=self.published.action_version:raise InterfaceMismatch('Wrong reversible map version')
            fresh=self.delegate.step(action,frame_id=frame_id,action_version=self.base_frame.action_version,**kwargs)
            return self.project(fresh)

    def real_action_mask(self,*,frame_id):
        if self.published.frame_id!=frame_id:raise StaleFrameError('Expired Cauldron mask')
        return self.published.policy_mask


def trim(f):
    return replace(f,state=replace(f.state,vector=f.state.vector[:-session.WIDTH],state_version=f.state.state_version.removesuffix(TAG)),action_version=f.action_version.removesuffix(TAG))


def checks_for(base):
    def check(f):
        suffix=f.state.vector[-6:];middle=trim(f)
        issues=base.audit_frame(middle)
        if suffix[0] not in (0,1) or any(x<0 or x>max(merchant.bottles.POTION_IDS) for x in suffix[1:]):
            issues.append(dict(kind='map_reward_memory_encoding',expected='source bit and at most five potion ids',actual=suffix))
        if suffix[0]:
            if f.state.vector[6]!=5 or not f.supported_actions[176] or any(a==0 and b for a,b in zip(suffix[1:-1],suffix[2:])):
                issues.append(dict(kind='map_return_inventory',expected='contiguous remembered potions and return',actual=suffix))
        elif any(suffix[1:]):issues.append(dict(kind='orphaned_map_reward',expected=(0,)*6,actual=suffix))
        return issues

    def transition(before,a,after):
        issues=base.audit_transition(trim(before),a,trim(after))
        old=before.state.vector[-6:];new=after.state.vector[-6:]
        if (new[0] and a==171) or (old[0] and a==176):
            reward=before if new[0] else after
            expected=[reward.state.vector[j+1] for j in range(322,706,6) if reward.state.vector[j]==3 and not reward.state.vector[j+4]]
            mem=new if new[0] else old
            if tuple(x for x in mem[1:] if x)!=tuple(expected) or before.state.vector[:6]!=after.state.vector[:6]:
                issues.append(dict(kind='cauldron_navigation_changed_rewards_or_player',expected=expected,actual=mem))
        return issues
    return SimpleNamespace(audit_frame=check,audit_transition=transition)


def wrap(parent):
    basic=bottles.wrap(parent)
    def make_engine(**kw):return session.install(basic.make_engine(**kw))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.install(engine)
        return Public(basic.make_session(e),e)
    @lru_cache
    def signature():
        old=basic.interface_signature();inputs=''.join(sha256((R7/n).read_bytes()).hexdigest() for n in SOURCES)
        def digest(s):return sha256((TAG+inputs+s).encode()).hexdigest()
        return replace(old,state_sha256=digest(old.state_sha256),state_decoder_sha256=digest(old.state_decoder_sha256),
                       action_source_sha256=digest(old.action_source_sha256),action_adapter_version=old.action_adapter_version+TAG,
                       action_version=old.action_version+TAG,action_contract_sha256=digest(old.action_contract_sha256),
                       observation_dimension=old.observation_dimension+6,state_version=old.state_version+TAG)
    return SimpleNamespace(__name__=parent.__name__+'.map_over_cauldron',__file__=__file__,make_engine=make_engine,make_session=make_session,
                           interface_signature=signature,checks=checks_for(basic.checks))
