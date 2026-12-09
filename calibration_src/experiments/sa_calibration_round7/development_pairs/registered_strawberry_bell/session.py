"""Physical Bell gifts with Strawberry's seven HP and a four-slot belt holding a Fairy."""
from experiments.reward_ui_adapter.adapter import require
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_boss_bell_gifts import session as base

prior,misc=base.prior,base.misc
items=base.ids(('STRAWBERRY','LETTER_OPENER','DEAD_BRANCH'))
inventory=set(base.ids(('CURSED_KEY','TUNGSTEN_ROD','POTION_BELT','CALLING_BELL')))
shelf=bind(prior.old.shelf,PASSIVE=set(items))
passive=bind(base.check,COUNTERS={k:0 for k in items})
def check(v,w,rows,index,start,end):
    if rows[index][:2]!=(2,items[0]):return passive(v,w,rows,index,start,end)
    gain=base.game.DIRECT_HP[items[0]]
    require(gain==7,'Unverified Strawberry health gain')
    target=list(w);target[0]-=gain;target[1]-=gain
    return passive(v,tuple(target),rows,index,start,end)

class Strawberry(base.Gifts):
    initial=bind(prior.old.Bell.__init__,shelf=shelf)
    __init__=bind(base.Gifts.__init__,PARTIES=(inventory,),GIFTS=(items,),
                 BATTLERS={int(base.effects.base.POTIONS['FAIRY_POTION'])+1},check=check)
    step=bind(base.Gifts.step,shelf=shelf,check=check)
attach=bind(prior.old.install,Bell=Strawberry)
def install(engine):
    if getattr(engine,'_registered_strawberry_fairy',False):return engine
    engine._registered_strawberry_fairy=True
    return attach(engine)
project=bind(prior.project,_project=bind(prior.old.project,Bell=Strawberry),Reward=Strawberry)
