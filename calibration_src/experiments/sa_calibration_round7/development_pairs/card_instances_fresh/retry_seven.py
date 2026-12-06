"""Resume validation with the existing seven-position Slime Boss original input driver."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...background_native import collect_fresh
from ...background_native.offscreen_probe import digest
from ...seven_runner import collect as seven
from . import observer,retry

def collect_owned(destination,declaration):
    declaration['development_seven_driver']=digest(observer.HERE/'retry_seven.py')
    def stage(root):
        game,args=observer.stage(root)
        declaration['development_observer_jar']=digest(game/'mods/R7VerifiedCharm.jar')
        return game,args
    return bind(seven.collect_owned,menu_probe=SimpleNamespace(stage=stage))(destination,declaration)

def run():
    collection=SimpleNamespace(**dict(vars(collect_fresh),collect_owned=collect_owned))
    return bind(retry.run,collect=collection)('random09','seven01')

if __name__=='__main__':run()
