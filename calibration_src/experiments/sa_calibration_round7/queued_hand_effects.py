"""Expose the battle effects still waiting after a potion is consumed during card selection."""
from dataclasses import replace
from hashlib import sha256
import json
from . import physical_city_choices as parent
from .bonfire_offerings import Session as Projected
from .campaign import HERE,sha
from .deep_state.box_rewards import permanent,session as parasite
from .development_rewards.encounters import session as encounters,chests
from .selection_inventory import belt

TAG="+r7-queued-hand-effects-v42"


def make_engine(*,neow_curse_timing="settled"):
    engine=parent.make_engine(neow_curse_timing=neow_curse_timing)
    return belt.install(chests.install(encounters.install(parasite.install(engine))))


class Session(Projected):
    def __init__(self,delegate,engine):
        super().__init__(delegate,engine)
        self.permanent=permanent.observer(engine)

    def project(self,frame):
        current=self.permanent(encounters.project(parasite.project(frame,self.engine),self.engine))
        state=current.state
        if len(state.vector)!=3173:
            raise ValueError("Expected the complete original parent observation")
        return replace(current,state=replace(state,vector=state.vector+belt.queue(current,self.engine),state_version=state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    return Session(belt.attach(parent.make_session(engine),engine),engine)


def interface_signature():
    old=parent.interface_signature()
    files=("queued_hand_effects.py","selection_inventory/belt.py","selection_inventory/belt.cpp","selection_inventory/schema.json",
        "selection_inventory/audit.py","development_rewards/encounters/session.py","development_rewards/encounters/chests.py",
        "deep_state/box_rewards/session.py","deep_state/box_rewards/implant.cpp","deep_state/box_rewards/permanent.py")
    pins={f:sha(HERE/f) for f in files}
    def derive(name):
        return sha256(json.dumps([name,pins],sort_keys=True).encode()).hexdigest()
    signature=replace(old,observation_dimension=3173+belt.WIDTH,state_version=old.state_version+TAG,
        state_sha256=derive(old.state_sha256),state_decoder_sha256=derive(old.state_decoder_sha256),
        action_source_sha256=derive(old.action_source_sha256),action_adapter_version=old.action_adapter_version+TAG)
    first=make_session().reset(1)
    signature.assert_model_dimensions(len(first.state.vector),len(first.supported_actions))
    if first.state.state_version!=signature.state_version or any(first.state.vector[3173:]):
        raise ValueError("Unexpected pending combat effects at a normal start")
    return signature
