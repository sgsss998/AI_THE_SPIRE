from pathlib import Path
from functools import lru_cache
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import belt
from ..remaining_belt import session as previous
from ...shop_range.audit import POT,REL
from . import effects
from .install import install_physical_hand_belt
from .delayed_memory import SettledMemory,single
HERE=Path(__file__).resolve().parent
POTIONS={'FRUIT_JUICE','LIQUID_MEMORIES'}
KNOWN=previous.KNOWN|previous.POTIONS

def menu(f,raw):
    current=previous.menu(f,raw)
    if current is None:return None
    drops,uses,complete=current;v=f.state.vector
    if complete:return current
    slots={j:POT.get(int(w)) for j,w in enumerate(v[17:17+int(v[16])]) if w}
    held={REL.get(int(w)) for w in v[32:112:2] if w}
    if not any(n in POTIONS for n in slots.values()) or 'TOY_ORNITHOPTER' in held:return current
    def extra(n):
        if n=='LIQUID_MEMORIES':return 'SACRED_BARK' not in held
        return n=='FRUIT_JUICE' and held.isdisjoint({'RED_SKULL','MAGIC_FLOWER','MARK_OF_THE_BLOOM'})
    added={70+j for j,n in slots.items() if extra(n)}
    return drops,uses|added,all(n in KNOWN|{'FAIRY_POTION'} or extra(n) for n in slots.values())

class Kernel:
    @staticmethod
    def expected(before,slot,wire,drink):
        out=list(before);out[17+slot]=0
        if drink and POT.get(wire)=='FRUIT_JUICE':
            bonus=10 if single.BARK in before[32:112:2] else 5
            for i in (0,1,898,899):out[i]+=bonus
        return out
    @staticmethod
    def apply(env,step,task,slot,wire,drink,target):
        if drink and POT.get(wire) in POTIONS:return effects.kernel().drink(env,step,task,slot,wire,-1 if target is None else target)
        return previous.Kernel.apply(env,step,task,slot,wire,drink,target)
    autoplay=staticmethod(previous.Kernel.autoplay)
    @staticmethod
    def queue(env):
        a=previous.Kernel.queue(env);b=effects.kernel().queue(env)
        if any(x and y for x,y in zip(a,b)):raise ValueError('Two effects occupy a physical queue position')
        return tuple(x or y for x,y in zip(a,b))
@lru_cache
def derived(cls):return type('HeldMemoryAfterHandConfirm',(SettledMemory,cls),{})
def install(engine):
    if not isinstance(engine,single.SingleMemoryMixin):raise ValueError('Existing physical single-memory executor required')
    engine.__class__=derived(type(engine))
    return install_physical_hand_belt(engine,menu,Kernel)
attach=_local_dependencies(belt.attach,menu=menu)
queue=_local_dependencies(belt.queue,kernel=lambda:Kernel)
