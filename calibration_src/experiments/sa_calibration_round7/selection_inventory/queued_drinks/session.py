"""Extend the same picker to ordinary non-targeted potion effects with audited vanilla power changes."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from .. import belt
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...shop_range.audit import POT
HERE=Path(__file__).resolve().parent
# Each entry is a native observable coordinate and the base potency. A two-part potion
# may spend Artifact to block the turn-end debit, so its independent check also reads that power.
EFFECTS={
    'BLOCK_POTION':(900,12),'ANCIENT_POTION':(989,1),'FLEX_POTION':(991,5),
    'DUPLICATION_POTION':(937,1),'STRENGTH_POTION':(991,2),'ESSENCE_OF_STEEL':(976,4),
    'DEXTERITY_POTION':(990,2),'ENERGY_POTION':(901,2),'GHOST_IN_A_JAR':(910,1),
    'LIQUID_BRONZE':(983,3),'SPEED_POTION':(990,5),
}
POTIONS=set(EFFECTS)
superset=belt.DRINKS|POTIONS
menu=_local_dependencies(belt.menu,DRINKS=superset)


@lru_cache(maxsize=1)
def extension():
    with TemporaryDirectory() as tmp:return belt.build(tmp,HERE/'effects.cpp','_r7_hand_power_belt')


class Kernel:
    @staticmethod
    def apply(env,step,task,slot,wire,drink):
        if drink and POT[wire] in POTIONS:return extension().drink(env,step,task,slot,wire)
        return belt.kernel().apply(env,step,task,slot,wire,drink)
    @staticmethod
    def autoplay(env):return belt.kernel().autoplay(env)
    @staticmethod
    def queue(env):
        a=belt.kernel().queue(env);b=extension().queue(env)
        if any(x and y for x,y in zip(a,b)):raise ValueError('Two handlers claimed the same pending potion')
        return tuple(x or y for x,y in zip(a,b))

install=_local_dependencies(belt.install,menu=menu,kernel=lambda:Kernel)
attach=_local_dependencies(belt.attach,menu=menu)
queue=_local_dependencies(belt.queue,kernel=lambda:Kernel)
