"""Check all retained original inputs and the three historical counterexamples against this signed build."""
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign,complete_shop_return_and_city as edition
from ...ordinary_pairs.reward_inventory.map_return.integration import compare,runner,geometry
from ...late_shops.courier.training import native_episode,gate
from ..native_events import oracles
HERE=Path(__file__).resolve().parent

def run(i):
    root=campaign.HERE/'background_native/development'/f'random0{i}/recording'
    out=HERE/'originals'/f'random0{i}'
    out.mkdir(parents=True,exist_ok=True)
    compare.run(root,edition.__name__,out)
    with geometry.for_runtime(edition):
        guard=SimpleNamespace(verify_episode=bind(gate.verify_episode,geometry=geometry))
        prove=bind(native_episode.run,edition=edition,HERE=HERE,campaign=runner,geometry=geometry,gate=guard)
        prove(i)

if __name__=='__main__':
    import sys
    if sys.argv[1:]==['oracles']:
        with geometry.for_runtime(edition):bind(oracles.run,geometry=geometry)(edition.__name__,campaign.HERE/'oracles/V77.json')
    else:
        for i in sys.argv[1:]:run(int(i))
