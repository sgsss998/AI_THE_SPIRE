from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,write
from .verify import HERE
def evidence():
    assert sha(JAR)==RETAIL
    mush,house,fish,dungeon='events.exordium.Mushrooms','relics.TinyHouse','relics.CeramicFish','dungeons.AbstractDungeon'
    methods=dump((mush,house,fish,dungeon,'helpers.PotionHelper','relics.OddMushroom'))
    fight=methods[mush]['buttonEffect(I)V'];reward=methods[house]['onEquip()V']
    assert any('LDC Odd Mushroom' in x for x in fight)
    assert any('BIPUSH 20' in x for x in fight) and any('BIPUSH 30' in x for x in fight)
    assert all(any(name in x for x in reward) for name in ('canUpgrade','miscRng','Collections.shuffle','randomLong','upgrade()V','increaseMaxHp','addGoldToRewards','getRandomPotion'))
    gain=methods[fish]['onObtainCard(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V']
    assert any('BIPUSH 9' in x for x in gain)
    act=methods[dungeon]['dungeonTransitionSetup()V'];assert any('0.75' in x for x in act)
    return dict(game=RETAIL,mushrooms=[x for x in fight if any(n in x for n in ('Odd Mushroom','BIPUSH 20','BIPUSH 30','random(II)','addGoldToRewards'))],
        original_house=reward,ceramic= gain,heal=[x for x in act if 199<=int(x.split(':',1)[0])<=232])
if __name__=='__main__':write(HERE/'RETAIL.json',evidence())
