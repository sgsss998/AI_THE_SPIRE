"""Verify Mango's immediate 14 maximum and current HP, the two passive gifts and the carried steel potion."""
from experiments.reward_ui_adapter.adapter import require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_boss_bell_gifts import session as base
prior=base.prior
misc=base.misc
rid=base.game.relic_id
MANGO=rid('MANGO')
names=('SNECKO_SKULL','BLUE_CANDLE','MANGO')
inventory=frozenset(base.ids(('RING_OF_THE_SNAKE','BRONZE_SCALES','BOTTLED_TORNADO','CALLING_BELL')))
items=base.ids(names)
shelf=bind(prior.old.shelf,PASSIVE=set(items))
passive=bind(base.check,COUNTERS={i:0 for i in items})
def check(v,w,rows,j,start,end):
    if rows[j][:2]!=(2,MANGO):return passive(v,w,rows,j,start,end)
    max_gain=int(base.game.DIRECT_HP[MANGO]);require(max_gain==14,'Unexpected Mango contract')
    baseline=list(w);baseline[0]-=max_gain;baseline[1]-=max_gain
    return passive(v,tuple(baseline),rows,j,start,end)

class Mango(base.Gifts):
    initial=bind(prior.old.Bell.__init__,shelf=shelf)
    __init__=bind(base.Gifts.__init__,PARTIES=(inventory,),GIFTS=(items,),
        BATTLERS={int(base.effects.base.POTIONS['ESSENCE_OF_STEEL'])+1},check=check)
    step=bind(base.Gifts.step,shelf=shelf,check=check)
attach=bind(prior.old.install,Bell=Mango)
def install(engine):
    if getattr(engine,'_registered_bottled_mango_bell',False):return engine
    engine._registered_bottled_mango_bell=True
    return attach(engine)
project=bind(prior.project,_project=bind(prior.old.project,Bell=Mango),Reward=Mango)
