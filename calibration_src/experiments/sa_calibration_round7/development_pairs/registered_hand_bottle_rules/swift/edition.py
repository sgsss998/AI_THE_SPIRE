"""Queue the original three-card draw and subsequent Toy Ornithopter heal during a hand discard."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..advanced import edition as toy
from ..bark import edition as parent

HERE=Path(__file__).resolve().parent
TAG='+swift-draw-and-toy-heal-v1'
FILES=('edition.py','queue.cpp','geometry.py','gym_env.py','../advanced/edition.py','../deferred/edition.py',
       '../../registered_dagger_roster/integration.py','../../../death_family/thief_rewards/observation/build.py')
WIRES={k for k,name in toy.POT.items() if name=='SWIFT_POTION'}
HEALS={1024+k for k in WIRES}

@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return toy.belt.build(tmp,HERE/'queue.cpp','_r7_swift_toy')
menu=bind(toy.menu,WIRES=WIRES,reader=reader)

class Public(toy.Public):
    project=bind(toy.parent.Public.project,menu=menu,reader=reader,TAG=TAG)
    step=bind(toy.Public.step,reader=reader)

clean=bind(toy.clean,TAG=TAG,HEALS=HEALS)
frame=bind(toy.frame,clean=clean,HEALS=HEALS)
transition=bind(toy.transition,clean=clean,WIRES=WIRES)
wrap=bind(toy.wrap,TAG=TAG,HERE=HERE,FILES=FILES,Public=Public,check_frame=frame,check_transition=transition)
runtime=wrap(parent)
parent_edition=runtime.parent_edition
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
