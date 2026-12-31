"""Expose a physically bound chest or Wheel prize when its complete acquisition is accounted for."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.reward_ui_adapter.adapter import Unsupported
from ...development_rewards.encounters import chests
from ...development_rewards.late_gaps.menus import EventBelt
from ...event_rewards import session as wheel
from ...event_results import session as game

INCENSE=game.relic_id('INCENSE_BURNER')
DOLL=game.relic_id('DU_VU_DOLL')
# The encoding stores a native relic counter plus one, including the native -1 sentinel.
START={game.relic_id(n):v for n,v in [('INCENSE_BURNER',1),('SUNDIAL',1),('THE_COURIER',0),('DARKSTONE_PERIAPT',0)]}
ordinary_receipt=bind(chests.receipt,counter=chests.counter|START)

def receipt(before,after,kind,item,rng,end):
    if kind!='relic' or item!=DOLL:
        return ordinary_receipt(before,after,kind,item,rng,end)
    previous=game.relics(before)
    if not 0<len(previous)<40 or item in dict(previous):return False
    deck=game.deck(before)
    number=1+sum(game.TYPES[str(card-1)]=='CURSE' for card,upgrade in deck)
    return (after[:6]==before[:6] and after[10:23]==before[10:23] and after[23]==before[23]+1
            and after[24:26]==before[24:26] and game.relics(after)==previous+((item,number),)
            and game.deck(after)==deck and rng==end)

class Chest(chests.Chest):
    _publish=bind(chests.Chest._publish,receipt=receipt)
    step=bind(chests.Chest.step,receipt=receipt)

class Wheel(wheel.EventRewards):
    _publish=bind(wheel.EventRewards._publish,IMMEDIATE=wheel.IMMEDIATE|START)
    step=bind(wheel.EventRewards.step,IMMEDIATE=wheel.IMMEDIATE|START)

def install(engine):
    owner=engine._inner.delegate
    previous=owner._capture
    def capture(source):
        frame=previous(source)
        old=owner._reward
        if frame.page!='COMBAT_REWARD' or source.done:
            return frame
        try:
            if type(old) is chests.Chest:
                missing={n for i,(k,n) in enumerate(old.rows) if k==2 and 110+i not in old._actions}
                if not missing.intersection(START.keys()|{DOLL}):return frame
                # The previous controller already verified physical ownership and the original key/relic link.
                new=Chest.__new__(Chest)
                new.__dict__=old.__dict__.copy()
                new._publish()
                if set(new._actions)==set(old._actions):return frame
            elif type(old) is EventBelt and type(old.reward) is wheel.EventRewards:
                rows=old.reward.rows
                if len(rows)!=2 or rows[0][:1]!=(wheel.RELIC,) or not rows[0][2] or rows[0][1] not in START or 110 in old.reward._actions:return frame
                transition=owner._transition
                if not transition or wheel.entry(owner._prior,source,transition[1])!=(wheel.RELIC,1):return frame
                new=EventBelt(Wheel(old.provider,old.core,(wheel.RELIC,1)),old.core)
                if 110 not in new.reward._actions:return frame
            else:return frame
        except Unsupported:return frame
        owner._reward=new
        return previous(source)
    owner._capture=capture
    return engine
