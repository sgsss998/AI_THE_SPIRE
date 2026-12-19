"""Use Forethought's physical input binding within the existing original-to-Gym comparison."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_rewards_and_guardian import originals as standard
from . import controls

def compose_with(parent_compose):
    def compose(source):
        return parent_compose(SimpleNamespace(**dict(vars(source),methods=controls.wrap(source.methods))))
    return compose

def suite(edition, output):
    previous=standard.previous
    def registered():
        validated,decoder=previous.prior.registered()
        sig=edition.interface_signature()
        if (sig.actions,sig.observation_dimension)!=(validated.actions,validated.observation_dimension):
            raise ValueError('Original comparison requires the registered action and state layouts')
        return sig,decoder
    joint=previous.prior.joint
    base=bind(joint.base,registered=registered)
    build=bind(joint.previous.build,registered=registered,geometry=edition.geometry,base=base,compose=compose_with(previous.compose))
    compare=bind(joint.previous.run,registered=registered,edition=edition,geometry=edition.geometry,build=build)
    return bind(joint.run,compare=compare,edition=edition,campaign=SimpleNamespace(files=previous.prior.campaign.files,HERE=output))

if __name__=='__main__':
    from .source import HERE,parent
    suite(parent.edition,HERE)(22)
