"""Derive menu rights from physical reward rows, available belt slots and actual claim handlers."""
from dataclasses import replace
from experiments.reward_ui_adapter.adapter import Unsupported
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from experiments.sa_calibration_round6.rewards.session import RewardDiscard
from experiments.treasure_reward_640.session import ChestRewards
from ..reward_family import ordinary_belt as belt,card_bundles,returned_gold
from ..combat_rewards.potion_click import PotionRewardControls
from ..combat_rewards.session import MonsterDiscard
from ..linked_loot import chests,purse
from ..special_loot.session import SpecialLoot,card_groups
from ..shop_range import session as bottles
from ..v32_settlement import session as pickup
from ..treasure_claims import session as treasure

COIN=treasure.relic_id('OLD_COIN')
ECTO=treasure.relic_id('ECTOPLASM')
IDOL=treasure.relic_id('BLOODY_IDOL')
SOURCES=(card_bundles.CardBundle,returned_gold.ReturnedGold,SpecialLoot,purse.LooterLoot,chests.Chest)

def coin_or_original(v,w,kind,item,initial,end):
    if kind!='relic' or item!=COIN:return pickup.checked_treasure(v,w,kind,item,initial,end)
    if {ECTO,IDOL}.intersection(dict(treasure.relics(v))) or item in dict(treasure.relics(v)) or not 0<v[23]<40:return False
    return (w[:2]==v[:2] and w[2]==v[2]+300 and w[3:6]==v[3:6] and w[10:23]==v[10:23] and w[23]==v[23]+1
            and w[24:26]==v[24:26] and treasure.relics(w)==treasure.relics(v)+((COIN,0),)
            and treasure.deck(w)==treasure.deck(v) and initial==end)

class Chest(treasure.Treasure):
    __init__=_local_dependencies(treasure.Treasure.__init__,PAYLOAD=set(pickup.COUNTER)|{COIN})
    _publish=_local_dependencies(treasure.Treasure._publish,receipt=coin_or_original)
    step=_local_dependencies(treasure.Treasure.step,receipt=coin_or_original)

class RewardsMixin:
    def _capture(self,source):
        before=self._prior;f=super()._capture(source);owner=self._reward
        if f.page not in ('COMBAT_REWARD','CARD_REWARD'):return f
        if type(owner) is ChestRewards and treasure.opened(before,source):
            try:self._reward=Chest(self._provider,self._delegate)
            except Unsupported:return f
        elif type(owner) is RewardDiscard:
            self._reward=belt.OrdinaryBelt(owner,self._provider)
        elif (type(owner) is PotionRewardControls and isinstance(owner.reward,MonsterDiscard)
                and any(p in bottles.OUTSIDE for p in source.state.vector[17:22])):
            self._reward=belt.OrdinaryBelt(owner.reward,self._provider)
        else:return f
        return super()._capture(source)

def vouchers(f,owner):
    if not owner.active or owner.p.step_count!=f.engine_steps or owner.provider.peek()!=owner.p:return None
    if type(owner) is chests.Chest:
        if f.page!='COMBAT_REWARD' or owner.selecting:return None
        physical=chests.rows(owner.provider,owner.p)
        if physical!=owner.rows:return None
        relic=next((n for k,n in physical if k==2),0)
        return [(k,n,relic if k==5 else 0,0,0,1) for k,n in physical if k!=6]
    physical=owner._read()
    if physical!=owner.rows:return None
    if owner.bundle is not None:
        if f.page!='CARD_REWARD':return None
        return [(*r[:5],1) for kind in (1,14) for r in physical if r[0]==kind and r[3]==owner.bundle]
    if f.page!='COMBAT_REWARD':return None
    res=[]
    for kind in (4,3):
        items=[r for r in physical if r[0]==kind]
        for j,r in enumerate(items):
            x=list(r[:5])
            if kind==4 and isinstance(owner,purse.LooterLoot):
                if len(items)!=len(owner.amounts.gold) or owner.amounts.gold[j][0]!=r[1]:return None
                x[2]=owner.amounts.gold[j][1]
            res.append((*x,1))
    return res+[(15,0,0,g,0,1) for g in card_groups(physical)]

def project(f,e):
    f=treasure.project(belt.project(f,e),e)
    if f.page not in ('COMBAT_REWARD','CARD_REWARD') or f.action_gaps!=('native_reward_legal_oracle_partial',):return f
    owner=e._inner.delegate._reward
    if type(owner) not in SOURCES:return f
    want=vouchers(f,owner);v=f.state.vector
    shown=[v[j:j+6] for j in range(322,706,6) if v[j] and not v[j+4]]
    if want!=shown:return f
    rights={110+i for i in range(len(shown))}|{177 if f.page=='CARD_REWARD' else 171}
    for j,p in enumerate(v[17:17+int(v[16])]):
        if p:
            if p not in bottles.POTION_IDS:return f
            rights.add(105+j)
            if p in bottles.OUTSIDE:rights.add(70+j)
    if not owner.frame().policy.unknown_actions and rights==set(owner._actions)=={i for i,x in enumerate(f.supported_actions) if x}:
        return replace(f,policy_mask=f.supported_actions,action_gaps=())
    return f
