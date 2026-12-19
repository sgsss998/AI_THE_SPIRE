"""Bind selectable relics and belt slots on earlier treasure adapters using measured pickup effects."""
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round5.chest.session import InkBottleChest
from experiments.treasure_reward_640.session import ChestRewards
from ..treasure_claims import session as core
from ..elite_claims import pickups
from ..shop_range.followup import effects
from ..event_results.shuffle import JAVA_MASK,MULT

def rid(s):return core.relic_id(s)
WHET=rid('WHETSTONE')
COUNTERS={rid(k):n for k,n in [('VAJRA',0),('CENTENNIAL_PUZZLE',0),('GREMLIN_HORN',0),('ORNAMENTAL_FAN',0),
                                 ('HAPPY_FLOWER',1),('INK_BOTTLE',1),('ODDLY_SMOOTH_STONE',0),('PEN_NIB',1),
                                 ('BAG_OF_MARBLES',0),('WHITE_BEAST_STATUE',0),('MATRYOSHKA',3),('PEAR',0),('POTION_BELT',0),('WHETSTONE',0)]}

def sharpen(v,initial):
    seq=effects.Sequence(initial);jstate=(seq.next()^MULT)&JAVA_MASK
    cards=list(core.deck(v));valid=[i for i,(c,u) in enumerate(cards) if not u and effects.TYPES[str(c-1)]=='ATTACK']
    for n in range(len(valid),1,-1):
        while True:
            jstate=(jstate*MULT+11)&JAVA_MASK;bits=jstate>>17
            k=bits%n if n&(n-1) else n*bits>>31
            if bits-k+n-1<1<<31 or not n&(n-1):break
        valid[n-1],valid[k]=valid[k],valid[n-1]
    for i in valid[:2]:cards[i]=(cards[i][0],1)
    return tuple(cards),seq.state()

def checked(v,w,op,item,initial,final):
    if op!='relic':return core.receipt(v,w,op,item,initial,final)
    if item not in COUNTERS or item in dict(core.relics(v)) or v[23]>=40:return False
    health=pickups.HEALTH.get(item,0)
    belt=int(item==pickups.BELT)*2
    cards,post=sharpen(v,initial) if item==WHET else (core.deck(v),initial)
    expect=list(v[:112]);i=32+2*int(v[23]);expect[23]+=1;expect[i:i+2]=[item,COUNTERS[item]]
    expect[0]+=health;expect[1]+=health;expect[16]+=belt
    return (w[:6]==tuple(expect[:6]) and w[10:26]==tuple(expect[10:26]) and w[32:112]==tuple(expect[32:112])
            and core.deck(w)==cards and final==post)

class Complete(core.Treasure):
    __init__=_local_dependencies(core.Treasure.__init__,PAYLOAD=set(COUNTERS))
    _publish=_local_dependencies(core.Treasure._publish,receipt=checked)
    step=_local_dependencies(core.Treasure.step,receipt=checked)

class OlderTreasureMixin:
    def _capture(self,source):
        before=self._prior;f=super()._capture(source)
        if type(self._reward) not in (ChestRewards,InkBottleChest) or not core.opened(before,source):return f
        try:fixed=Complete(self._provider,self._delegate)
        except Unsupported:return f
        self._reward=fixed
        return super()._capture(source)
