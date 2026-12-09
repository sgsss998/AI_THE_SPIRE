"""Review ordinary hand potions, linked rewards and holdings at pending event results."""
from dataclasses import replace
from . import queued_hand_effects as parent,event_resources
from .opening_inventory import version
from .selection_inventory.queued_drinks import session as drinks
from .development_rewards.late_gaps import keys,menus,elite_bottle,box_purses,wheel_purses,box_boss,box_ecto

TAG="+r7-hand-potions-and-rewards-v43"
REWARDS=(keys,menus,elite_bottle,box_purses,wheel_purses,box_boss,box_ecto)


def make_engine(*,neow_curse_timing="settled"):
    env=parent.parent.make_engine(neow_curse_timing=neow_curse_timing)
    env=parent.chests.install(parent.encounters.install(parent.parasite.install(env)))
    for module in REWARDS:
        env=module.install(env)
    return drinks.install(env)


class Session(parent.Session):
    def project(self,frame):
        e=self.engine
        current=self.permanent(parent.encounters.project(parent.parasite.project(frame,e),e))
        for module in REWARDS:
            current=module.project(current,e)
        current=event_resources.project(current,e)
        state=current.state
        if len(state.vector)!=3173:
            raise ValueError("Expected a complete inherited combat observation")
        return replace(current,state=replace(state,vector=state.vector+drinks.queue(current,e),
                                             state_version=state.state_version+parent.TAG+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(drinks.attach(parent.parent.make_session(engine),engine),engine)


def interface_signature():
    files=("hand_potions_and_rewards.py","event_resources.py","selection_inventory/audit_costs.py",
        "selection_inventory/queued_drinks/session.py","selection_inventory/queued_drinks/audit.py",
        "selection_inventory/queued_drinks/effects.cpp","selection_inventory/queued_drinks/schema.json")
    rewards=tuple("development_rewards/late_gaps/"+m.__name__.split(".")[-1]+".py" for m in REWARDS)
    return version(parent.interface_signature(),make_session,TAG,files+rewards)
