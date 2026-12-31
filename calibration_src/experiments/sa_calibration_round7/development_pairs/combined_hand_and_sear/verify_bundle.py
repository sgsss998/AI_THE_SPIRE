"""Repeat the joint development evidence in a fresh output directory."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..combined_combat import natural, suite as former_suite
from ..hexaghost_terminal import verify as sear
from . import acceptance, campaign, edition, evidence, native_compare, ninth, suite


def run(folder):
    folder.mkdir(parents=True, exist_ok=False)
    (folder / 'bowl').mkdir()
    evidence.fixed_eleven(folder)
    evidence.new_branches(folder)
    evidence.roster(folder)
    evidence.bottles(folder)
    evidence.base.pair.compare(edition, folder / 'CARD_PAIR.json')
    evidence.bowl(folder / 'bowl')
    evidence.belt(folder)
    runtime = SimpleNamespace(files=campaign.files, HERE=folder, worker=campaign.worker)
    bind(natural.run, campaign=runtime, edition=edition)()
    write_sear = lambda path, data: campaign.files.write(folder / 'HEXA_SEAR.json', data)
    bind(sear.run, campaign=SimpleNamespace(write=write_sear))(edition, True)
    suite.run(range(1, 10), folder / 'ORIGINAL9.json')
    ninth.run(folder)
    check = bind(former_suite.check, campaign=campaign, native_compare=native_compare, acceptance=acceptance)
    campaign.files.write(folder / 'ORIGINAL_JOB.json', {
        'edition': campaign.DEFAULT,
        'signature': edition.interface_signature().state_sha256,
        'rows': [check(campaign.DEFAULT, 6)],
    })


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    run(parser.parse_args().directory)
