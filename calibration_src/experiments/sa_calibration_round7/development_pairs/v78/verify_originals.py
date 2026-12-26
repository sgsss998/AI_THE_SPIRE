"""Recheck the five naturally finished original recordings and permanent event examples."""
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign, returned_shop_and_card_identity as edition
from ...ordinary_pairs.reward_inventory.map_return.integration import geometry
from ..v77 import verify_originals as previous
from ..native_events import oracles

HERE = Path(__file__).resolve().parent
run = bind(previous.run, edition=edition, HERE=HERE)
if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['oracles']:
        with geometry.for_runtime(edition):
            bind(oracles.run, geometry=geometry)(edition.__name__, campaign.HERE / 'oracles/V78.json')
    else:
        for value in sys.argv[1:]:
            run(int(value))
