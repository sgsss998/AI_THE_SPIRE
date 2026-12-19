"""Replay or record original games against a single, named public edition."""
import argparse
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_chests_and_transforms import originals as previous
from . import edition


def suite(edition, output):
    def registered():
        validated, decoder = previous.prior.registered()
        signature = edition.interface_signature()
        if (signature.actions, signature.observation_dimension) != (validated.actions, validated.observation_dimension):
            raise ValueError('Unregistered original comparison layout')
        return signature, decoder
    joint = previous.prior.joint
    base = bind(joint.base, registered=registered)
    build = bind(joint.previous.build, registered=registered, geometry=edition.geometry,
                 base=base, compose=previous.compose)
    compare = bind(joint.previous.run, registered=registered, edition=edition, geometry=edition.geometry, build=build)
    return SimpleNamespace(record=bind(previous.prior.record, edition=edition, compare=compare),
                           run=bind(joint.run, compare=compare, edition=edition,
                                    campaign=SimpleNamespace(files=previous.prior.campaign.files, HERE=output)))

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('operation', choices=('record','compare'))
    cli.add_argument('numbers', type=int, nargs='+')
    options = cli.parse_args()
    test = suite(edition, Path(__file__).resolve().parent)
    for number in options.numbers:
        if options.operation == 'record':
            test.record(number)
        test.run(number)
