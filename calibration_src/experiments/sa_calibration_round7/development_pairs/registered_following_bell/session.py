"""Settle the three independent Calling Bell gifts and persist existing bottled skill identity."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_boss_bell_gifts import session as base

prior=base.prior
misc=base.misc
rid=base.game.relic_id
gifts=tuple(tuple(base.ids(row)) for row in (
    ('ORICHALCUM','BLUE_CANDLE','PRAYER_WHEEL'),('VAJRA','DARKSTONE_PERIAPT','ICE_CREAM'),
    ('REGAL_PILLOW','ETERNAL_FEATHER','GAMBLING_CHIP')))
counters={item:0 for group in gifts for item in group}
parties=[set(base.ids(row+('CALLING_BELL',))) for row in (
    ('WRIST_BLADE','ODDLY_SMOOTH_STONE','BRONZE_SCALES'),('FUSION_HAMMER','THE_COURIER','SHURIKEN'),
    ('CURSED_KEY','ORICHALCUM','STRAWBERRY','BOTTLED_LIGHTNING'))]
battle_only={int(base.effects.base.POTIONS['POISON_POTION'])+1}
shelf=bind(prior.old.shelf,PASSIVE=set(counters))
check=bind(base.check,COUNTERS=counters)

class Following(base.Gifts):
    initial=bind(prior.old.Bell.__init__,shelf=shelf)
    __init__=bind(base.Gifts.__init__,PARTIES=parties,GIFTS=gifts,BATTLERS=battle_only,check=check)
    step=bind(base.Gifts.step,shelf=shelf,check=check)
attach=bind(prior.old.install,Bell=Following)
def install(engine):
    if getattr(engine,'_registered_following_bell',False):return engine
    engine._registered_following_bell=True
    return attach(engine)
project=bind(prior.project,_project=bind(prior.old.project,Bell=Following),Reward=Following)
