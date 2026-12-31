"""Compare fresh original decisions with the edition used in the registered 367 campaign."""
import argparse
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_random12_boundaries import compare as room
from ..registered_family_candidate import originals as prior
from . import edition

HERE=Path(__file__).resolve().parent
geometry=edition.geometry
compose=room.compose

def registered():
    registered_parent, decoder=prior.registered()
    signature=edition.interface_signature()
    if (signature.actions,signature.observation_dimension)!=(registered_parent.actions,registered_parent.observation_dimension):
        raise ValueError('Independent original comparator must verify the new layout')
    return signature,decoder

base=bind(prior.joint.base,registered=registered)
build=bind(prior.joint.previous.build,registered=registered,geometry=geometry,base=base,compose=room.compose)
compare=bind(prior.joint.previous.run,registered=registered,edition=edition,geometry=geometry,build=build)
run=bind(prior.joint.run,compare=compare,campaign=SimpleNamespace(files=prior.campaign.files,HERE=HERE),edition=edition)
record=bind(prior.record,edition=edition,compare=compare)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=('record','compare'));parser.add_argument('number',nargs='+',type=int)
    args=parser.parse_args()
    for n in args.number:
        if args.operation=='record':record(n)
        run(n)
