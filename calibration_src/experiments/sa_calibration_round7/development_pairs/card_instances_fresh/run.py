"""Capture a new blank-seed retail game and compare its decisions with the card-instance encoding."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign
from ...background_native import development_start
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state import full
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import native_compare

def run(name):
    adapter = SimpleNamespace(adjudicate=native_compare.adjudicate, read=campaign.read)
    return bind(development_start.run, adjudicate=adapter)(full.__name__, name)

if __name__ == "__main__":
    import sys
    print(run(sys.argv[1]), flush=True)
