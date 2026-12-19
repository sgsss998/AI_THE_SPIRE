"""Capture fresh game-assigned A20 seeds and pass only the resulting journal to the simulator."""
import shutil
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign
from ...background_native import collect_fresh as collect,development_start
from ...background_native.offscreen_probe import digest
from ...seven_runner import native_menu
from ..card_instances_fresh import observer
from ..combined_hand_and_sear import native_compare
from ..combined_shop_bandits import edition

HERE=Path(__file__).resolve().parent
def owned(dest,declaration):
    def stage(root):
        game,args=observer.stage(root)
        shutil.copyfile(collect.HERE/'fresh_peer.py',root/'original_peer.py')
        shutil.copyfile(native_menu.__file__,root/'native_menu.py')
        declaration['development_input_components']={p.name:digest(p) for p in (
            root/'native_menu.py',root/'original_peer.py',HERE/'fresh_peer.py',game/'mods/R7VerifiedCharm.jar')}
        return game,args
    with TemporaryDirectory(prefix='r7-combined-input-',dir='/private/tmp') as temp:
        staging=Path(temp)
        shutil.copyfile(HERE/'fresh_peer.py',staging/'fresh_peer.py')
        shutil.copyfile(collect.HERE/'hand_wire.py',staging/'hand_wire.py')
        return bind(collect.collect_owned,HERE=staging,menu_probe=SimpleNamespace(stage=stage))(dest,declaration)

def run(name):
    worker=bind(collect.worker,collect_owned=owned)
    recorder=SimpleNamespace(**dict(vars(collect),worker=worker))
    advisor=SimpleNamespace(adjudicate=native_compare.adjudicate,read=campaign.read)
    return bind(development_start.run,collect=recorder,adjudicate=advisor)(edition.__name__,name)
if __name__=='__main__':
    import sys
    print(run(sys.argv[1]),flush=True)
