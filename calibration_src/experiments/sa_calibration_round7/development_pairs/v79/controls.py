"""Check the six independent original games and keep the exact original-game input sequence."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign, returned_shop_and_bowl_rewards as edition
from ..v78 import sixth, retail_names
from ...late_shops.courier.training import native_episode,gate
from ...ordinary_pairs.reward_inventory.map_return.integration import geometry
from ..native_events import oracles
HERE=Path(__file__).resolve().parent
def run(i):
    folder=campaign.HERE/'background_native/development'/f'random0{i}'/'recording'
    dest=HERE/'originals'/f'random0{i}'
    retail_names.run(folder,edition.__name__,dest)
    with geometry.for_runtime(edition):
        validator=SimpleNamespace(verify_episode=bind(gate.verify_episode,geometry=geometry))
        bind(native_episode.run,edition=edition,HERE=HERE,campaign=SimpleNamespace(worker=sixth.worker),geometry=geometry,gate=validator)(i)
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['oracles']:
        with geometry.for_runtime(edition):
            bind(oracles.run,geometry=geometry)(edition.__name__,campaign.HERE/'oracles/V79.json')
    else:
        for n in sys.argv[1:]:run(int(n))
