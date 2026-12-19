from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,write
from .survey import HERE

def evidence():
    assert sha(JAR)==RETAIL
    cls=('rooms.AbstractRoom','rooms.MonsterRoomElite','rewards.RewardItem','events.exordium.DeadAdventurer','relics.Abacus',
         'relics.DarkstonePeriapt','relics.QuestionCard','relics.Whetstone','relics.Pear','relics.Matryoshka','rewards.chests.AbstractChest',
         'characters.AbstractPlayer','screens.CombatRewardScreen','dungeons.AbstractDungeon')
    m=dump(cls)
    def method(index,key):return m[cls[index]][key]
    def terms(lines,needles):
        assert all(any(q in line for line in lines) for q in needles),needles
        return [line for line in lines if any(q in line for q in needles)]
    boss=[s for s in method(0,'update()V') if 620<=int(s.split(':')[0])<=658]
    addition=method(2,'applyGoldBonus(Z)V')
    obtains=method(5,'onObtainCard(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V')
    hook=method(9,'onChestOpen(Z)V');opened=method(10,'open(Z)V')
    flow=terms(opened,('onChestOpen(Z)','addRelicToRewards','ArrayList.size','addSapphireKey'))
    assert all(key not in m[cls[4]] for key in ('onGainGold(I)V','onMasterDeckChange()V','onObtainCard(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V'))
    go=method(3,'buttonEffect(I)V')
    assert any('addGoldToRewards' in q for q in go) and any('enterCombat' in q for q in go)
    market=method(12,'setupItemReward()V')
    return dict(original=RETAIL,ascension13_boss_purse=terms(boss,('BIPUSH 100','BIPUSH -5','ICONST_5','LDC 0.75','MathUtils.round')),
        idol=terms(addition,('Golden Idol','LDC 0.25','MathUtils.round')),
        darkstone=terms(obtains,('CardColor.CURSE','BIPUSH 6','increaseMaxHp')),abacus=sorted(m[cls[4]]),
        ectoplasm=method(11,'gainGold(I)V')[:9],two_bundles=terms(market,('Prayer Wheel','RewardItem.<init>')),
        dead_adventurer=terms(go,('addGoldToRewards','addRelicToRewards','enterCombat')),elite=terms(method(1,'dropReward()V'),('addRelicToRewards',)),
        question_card=method(6,'changeNumberOfCardsInReward(I)I'),whetstone=terms(method(7,'onEquip()V'),('CardType.ATTACK','canUpgrade','randomLong','shuffle','upgrade()V')),
        pear=terms(method(8,'onEquip()V'),('BIPUSH 10','increaseMaxHp')),matryoshka=terms(hook,('counter:I','ISUB','addRelicToRewards')),
        original_key_link=flow)
if __name__=='__main__':write(HERE/'RETAIL.json',evidence())
