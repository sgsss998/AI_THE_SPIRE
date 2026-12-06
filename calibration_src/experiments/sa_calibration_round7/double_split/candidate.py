from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from . import coordinates,audit
from experiments.sa_calibration_round6.reference import sha
from .. import city_inventory as parent
from . import session
make_engine=parent.make_engine
def make_session(engine=None):
    e=make_engine() if engine is None else engine
    return session.attach(parent.make_session(e),e)
def signature(previous):
    h="".join(sha(Path(m.__file__)) for m in (session,coordinates,audit))
    def digest(prev):return sha256((prev+h).encode()).hexdigest()
    return replace(previous,actions=session.WIDTH,observation_dimension=previous.observation_dimension+session.SUFFIX,
         action_version=previous.action_version+session.TAG,action_adapter_version=previous.action_adapter_version+session.TAG,
         action_coordinates=previous.action_coordinates+session.TAG,action_contract_sha256=digest(previous.action_contract_sha256),
         state_version=previous.state_version+session.TAG,state_sha256=digest(previous.state_sha256),
         action_source_sha256=digest(previous.action_source_sha256),state_decoder_sha256=digest(previous.state_decoder_sha256))
def interface_signature():return signature(parent.interface_signature())


def wrap(parent_edition,checks=None):
    """Install outside any version with the original 193 controls and its own validators."""
    def factory(engine=None):
        e=parent_edition.make_engine() if engine is None else engine
        return session.attach(parent_edition.make_session(e),e)
    def interface():
        previous=parent_edition.interface_signature()
        if previous.actions!=193 or previous.observation_dimension<3173:raise ValueError('Expected a supported original five-target edition')
        return signature(previous)
    return SimpleNamespace(__name__=parent_edition.__name__+'.double_split',__file__=__file__,make_engine=parent_edition.make_engine,
        make_session=factory,interface_signature=interface,checks=audit.for_parent(checks) if checks else audit)
