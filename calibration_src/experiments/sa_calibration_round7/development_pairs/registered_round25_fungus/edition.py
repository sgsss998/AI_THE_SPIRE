"""Share the previously verified mixed-room death clock with a lethal ordinary Strike."""
from pathlib import Path
from hashlib import sha256
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_round22_fungus import edition as original
from ..registered_combat_timing_and_retain import edition as base
from ..registered_rewards_and_guardian.composition import compose
from . import clock

HERE=Path(__file__).resolve().parent
TAG='+mixed-room-spore-death-clock-v2'
values=bind(original.values,clock=clock)

class Public(original.Public):
    project=bind(original.Public.project,values=values,TAG=TAG)
    step=bind(original.Public.step,clock=clock)

def wrap(parent):
    for file,expected in ((original.__file__,'94c507e7ae1b9fd571824565b7fb7efe326f398ae965f3c878a803ae555d07a3'),
                          (clock.previous.__file__,'237bae495d8ec205cfc801e65dae21aef0d6d574401afc5f191833b7ba98234a')):
        if sha256(Path(file).read_bytes()).hexdigest()!=expected:raise ValueError('Mixed-room clock dependency changed')
    return bind(original.wrap,HERE=HERE,TAG=TAG,Public=Public,values=values,__file__=__file__,__name__=__name__)(parent)

parent_geometry=base.parent_geometry
assert base.rules[-1] is original.wrap
rules=base.rules[:-1]+(wrap,)
runtime,geometry,SilentA20=compose(parent_geometry,rules)
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
