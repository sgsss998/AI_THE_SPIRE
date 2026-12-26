"""Use physical monster rows for Weak and Fear during an open original hand picker."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import belt
from ..targeted_belt import session as previous
from ...shop_range.audit import POT,REL
from ..targeted_belt.install import install_physical_hand_belt
HERE=Path(__file__).resolve().parent
TARGETS={'FIRE_POTION','POISON_POTION'}
SINGLE={'CUNNING_POTION','SWIFT_POTION','CULTIST_POTION'}
POTIONS=TARGETS|SINGLE
KNOWN=previous.KNOWN|previous.POTIONS
def menu(f,raw):
    current=previous.menu(f,raw)
    if current is None:return None
    drops,uses,complete=current;values=f.state.vector
    if complete or any(REL.get(int(w))=='TOY_ORNITHOPTER' for w in values[32:112:2] if w):return current
    slots={j:POT.get(int(w)) for j,w in enumerate(values[17:17+int(values[16])]) if w}
    if not any(name in POTIONS for name in slots.values()):return current
    rows=tuple(values[993+52*i:1000+52*i] for i in range(5))
    if any(row!=raw.raw_base[993+52*i:1000+52*i] for i,row in enumerate(rows)):return current
    active=[i for i,row in enumerate(rows) if row[0]>0 and row[1]>0 and row[4:7]==(0,0,1)]
    added={70+j for j,name in slots.items() if name in SINGLE}
    added.update(75+5*i+j for i in active for j,name in slots.items() if name in TARGETS)
    complete=all(n in KNOWN|SINGLE|{'FAIRY_POTION'} or n in TARGETS and bool(active) for n in slots.values())
    return drops,uses|added,complete

@lru_cache(maxsize=1)
def extension():
    with TemporaryDirectory() as tmp:return belt.build(tmp,HERE/'effects.cpp','_r7_hand_final_effects')

class Kernel:
    @staticmethod
    def apply(env,step,task,slot,wire,drink,target):
        name=POT.get(wire)
        if drink and name in POTIONS:
            if (target is not None)!=(name in TARGETS):raise ValueError('Physical potion target mismatch')
            return extension().drink(env,step,task,slot,wire,-1 if target is None else target)
        return previous.Kernel.apply(env,step,task,slot,wire,drink,target)
    autoplay=staticmethod(previous.Kernel.autoplay)
    @staticmethod
    def queue(env):
        a=previous.Kernel.queue(env);b=extension().queue(env)
        if any(x and y for x,y in zip(a,b)):raise ValueError('Two effects share one pending queue position')
        return tuple(x or y for x,y in zip(a,b))

def install(engine):return install_physical_hand_belt(engine,menu,Kernel)
attach=_local_dependencies(belt.attach,menu=menu)
queue=_local_dependencies(belt.queue,kernel=lambda:Kernel)
