"""Compare previous original-game development recordings on a signed process-aware successor."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import campaign as files
from ..late_shops.courier.training import compare, native_episode


def run(module_name, folder, indexes):
    edition = import_module(module_name)
    replay = bind(native_episode.run, edition=edition, HERE=folder)
    for index in indexes:
        source = files.HERE / 'background_native/development' / f'random0{index}' / 'recording'
        dest = folder / 'originals' / f'random0{index}'
        dest.mkdir(parents=True, exist_ok=True)
        compare.run(source, module_name, dest)
        replay(index)


if __name__ == '__main__':
    cli = ArgumentParser()
    cli.add_argument('edition')
    cli.add_argument('folder', type=Path)
    cli.add_argument('indexes', nargs='+', type=int)
    args = cli.parse_args()
    if any(index<1 or not (files.HERE/'background_native/development'/f'random0{index}'/'recording'/'RESULT.json').is_file() for index in args.indexes):
        cli.error('Expected a completed original-game recording for every requested index')
    run(args.edition, args.folder, args.indexes)
