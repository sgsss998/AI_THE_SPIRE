from dataclasses import replace
from functools import lru_cache
from types import SimpleNamespace

from ...bonfire_offerings import Session as BaseSession
from ...opening_inventory import version
from . import session, audit

TAG='+r7-verified-reward-bottles-v1'
SOURCES=('ordinary_pairs/reward_inventory/candidate.py','ordinary_pairs/reward_inventory/session.py',
         'advanced_choices/rewards.py','linked_loot/purse.py','late_shops/gifts/session.py','reward_family/ordinary_belt.py',
         'reward_family/session.py','shop_range/session.py','shop_range/followup/effects.py',
         'ordinary_pairs/reward_inventory/audit.py')


class Public(BaseSession):
    def project(self,frame):
        f=session.project(frame,self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))


def wrap(parent):
    def make_engine(**kw):return session.install(parent.make_engine(**kw))
    def make_session(engine=None):
        e=make_engine() if engine is None else session.install(engine)
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():return version(parent.interface_signature(),make_session,TAG,SOURCES)
    return SimpleNamespace(__name__=parent.__name__+'.reward_bottles',__file__=__file__,make_engine=make_engine,make_session=make_session,
                           checks=audit.extend(parent.checks),interface_signature=signature)
