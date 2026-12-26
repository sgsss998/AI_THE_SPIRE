"""Start a real blank-seed developmental original; record through its natural end before independent comparison."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign,panache_relics_and_encounters as edition
from ...background_native import development_start
from ...deep_state.historical_routes.current.build_paths.panache.wide import native_compare
def run(name):
    adapter=SimpleNamespace(adjudicate=native_compare.adjudicate,read=campaign.read)
    return bind(development_start.run,adjudicate=adapter)(edition.__name__,name)
if __name__=='__main__':
    import sys
    print(run(sys.argv[1]),flush=True)
