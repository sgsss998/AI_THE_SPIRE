"""Read live Singing Bowl choices and preserve purse and store payment semantics."""
from dataclasses import replace
from . import physical_fires_and_loot as parent
from .changing_rewards import session as rewards
from .late_shops.payment import session as payment
from .shop_range.followup import session as shop
from .bonfire_offerings import Session as Projected
from .opening_inventory import version

TAG="+r7-reward-changes-and-payment-v60"

def make_engine(*,neow_curse_timing="settled"):
    engine=parent.make_engine(neow_curse_timing=neow_curse_timing)
    return rewards.install(payment.install(engine))

class Session(Projected):
    def project(self,frame):
        f=rewards.project(shop.project(frame,self.engine),self.engine)
        return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)

def interface_signature():
    files=("reward_changes_and_payment.py","changing_rewards/session.py","late_shops/payment/session.py","late_shops/payment/purge.cpp")
    return version(parent.interface_signature(),make_session,TAG,files)
