"""Certify Neow and ordinary reward controls, physical slime descendants and staged discard inputs."""
from dataclasses import replace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from . import city_and_shrines as parent
from .advanced_choices import rewards
from .dome import descendants
from .ordinary_followup import discards
from .opening_inventory import version

TAG="+r7-followup-routes-v37"


class Setup(rewards.RewardsMixin,parent.Setup):
    pass


class Engine(parent.Engine):
    setup_class=Setup


native_build=_local_dependencies(parent.targets.parent.city_claims.make_engine,
          build=_local_dependencies(parent.targets.parent.city_claims.build,Engine=Engine))
make_engine=_local_dependencies(parent.targets.parent.make_engine,build=native_build)


class Session(parent.targets.parent.bonfire_offerings.Session):
    def project(self,frame):
        current=rewards.project(frame,self.engine)
        return replace(current,state=replace(current.state,state_version=current.state.state_version+TAG))


def make_session(engine=None):
    engine=make_engine() if engine is None else engine
    target=parent.assemble_targets(engine)
    physical=descendants.attach(discards.attach(target),engine)
    owner=parent.Session(parent.previous.Session(physical,engine),engine)
    return Session(owner,engine)


def interface_signature():
    return version(parent.interface_signature(),make_session,TAG,(
        "followup_routes.py","ordinary_followup/discards.py","dome/descendants.py","advanced_choices/rewards.py",
    ))
