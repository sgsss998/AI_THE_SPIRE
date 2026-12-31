"""Use the verified passive observer on a fresh, game-generated development seed."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign
from ...background_native import collect_fresh as collect,development_start
from ...background_native.offscreen_probe import digest
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state import full
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import native_compare
from . import observer

def owned(destination,declaration):
    def stage(root):
        game,args=observer.stage(root)
        declaration['development_observer']={
            'jar':digest(game/'mods/R7VerifiedCharm.jar'),
            'sources':{name:digest(observer.HERE/name) for name in ('observer.py','CharmReceipt.java','fresh_observer.py')}}
        return game,args
    return bind(collect.collect_owned,menu_probe=SimpleNamespace(stage=stage))(destination,declaration)

def run(name):
    worker=bind(collect.worker,collect_owned=owned)
    adapter=SimpleNamespace(adjudicate=native_compare.adjudicate,read=campaign.read)
    collector=SimpleNamespace(**dict(vars(collect),worker=worker))
    return bind(development_start.run,adjudicate=adapter,collect=collector)(full.__name__,name)

if __name__=='__main__':
    import sys
    print(run(sys.argv[1]),flush=True)
