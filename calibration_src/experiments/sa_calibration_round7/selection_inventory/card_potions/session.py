from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from .. import belt
from ..queued_drinks import session as previous
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...shop_range.audit import POT
HERE=Path(__file__).resolve().parent
DISCOVERY={'POWER_POTION':'POWER','ATTACK_POTION':'ATTACK','SKILL_POTION':'SKILL','COLORLESS_POTION':'COLORLESS'}
POTIONS=set(DISCOVERY)|{'BLESSING_OF_THE_FORGE'}
menu=_local_dependencies(belt.menu,DRINKS=previous.superset|POTIONS)
@lru_cache(maxsize=1)
def extension():
    with TemporaryDirectory() as tmp:return belt.build(tmp,HERE/'cards.cpp','_r7_hand_card_potions')
class Kernel:
    @staticmethod
    def apply(env,step,task,slot,wire,drink):
        if drink and POT[wire] in POTIONS:return extension().drink(env,step,task,slot,wire)
        return previous.Kernel.apply(env,step,task,slot,wire,drink)
    autoplay=staticmethod(previous.Kernel.autoplay)
    @staticmethod
    def queue(env):
        a=previous.Kernel.queue(env);b=extension().queue(env)
        if any(x and y for x,y in zip(a,b)):raise ValueError('Two pending effects in one physical slot')
        return tuple(x or y for x,y in zip(a,b))
install=_local_dependencies(belt.install,menu=menu,kernel=lambda:Kernel)
attach=_local_dependencies(belt.attach,menu=menu)
queue=_local_dependencies(belt.queue,kernel=lambda:Kernel)
