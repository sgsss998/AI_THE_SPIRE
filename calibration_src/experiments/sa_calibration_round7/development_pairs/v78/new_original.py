"""Start a uniquely registered retail game with no seed, then compare only once the game ends."""
from argparse import ArgumentParser
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign, returned_shop_and_card_identity as edition
from ...background_native import archive, development_start
from ...ordinary_pairs.reward_inventory.map_return.integration import compare
from .. import blank_original

def start(name):
    adjudicator = bind(blank_original.checked_original, compare=compare)
    adapter = SimpleNamespace(adjudicate=adjudicator, read=campaign.read)
    result = bind(development_start.run, adjudicate=adapter)(edition.__name__, name)
    root = campaign.HERE / 'background_native/development' / name
    source = root / 'recording'
    assert result['generated_by_original'] and result['original_seed_set'] is False
    local = root / f'{name}-local.tar.gz'
    portable = root / f'{name}-portable.tar.gz'
    archive.pack(source, local)
    proof = archive.portable_copy(local, portable)
    campaign.write(root / 'PUBLICATION.json', dict(archive=portable.name, sha256=campaign.sha(portable), receipt=proof))
    print(result['seed'],result['native_steps'],result['floor'],result['first_difference'],flush=True)

if __name__ == '__main__':
    cli = ArgumentParser()
    cli.add_argument('name')
    start(cli.parse_args().name)
