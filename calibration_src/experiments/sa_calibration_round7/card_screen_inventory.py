"""Complete witnessed campfire upgrade and Golden Wing screens with a carried combat potion."""
from . import city_inventory as parent
from .assemble_engine import factory
from .event_inventory.grids import CardInventory
from .development_rewards.deep import session as deep_rewards
from .opening_inventory import version
from .bonfire_offerings import Session as Projected
from dataclasses import replace

TAG="+r7-card-screen-inventory-v40"

class Engine(CardInventory,parent.Engine):
    pass

build=factory(Engine)

def make_engine(*,neow_curse_timing="settled"):
    return deep_rewards.install(parent.parent.bottle.install(build(neow_curse_timing=neow_curse_timing)))

class Session(Projected):
    def project(self,frame):
        current=deep_rewards.project(frame,self.engine)
        return replace(current,state=replace(current.state,state_version=current.state.state_version+TAG))

def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(parent.make_session(engine),engine)

def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,("card_screen_inventory.py","event_inventory/grids.py","development_rewards/deep/session.py"))
