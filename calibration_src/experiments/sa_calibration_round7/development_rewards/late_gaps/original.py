from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,write
from .survey import HERE

def evidence():
    assert sha(JAR)==RETAIL
    cls=('rooms.MonsterRoomElite','rewards.RewardItem','relics.PenNib','screens.CombatRewardScreen','potions.FruitJuice','events.shrines.WomanInBlue',
         'relics.BottledLightning','relics.BottledTornado','characters.AbstractPlayer')
    d=dump(cls)
    def select(i,method,*terms):
        lines=d[cls[i]][method]
        assert all(any(t in line for line in lines) for t in terms)
        return [line for line in lines if any(t in line for t in terms)]
    get=next(k for k in d[cls[4]] if k.startswith('use('))
    return dict(game=RETAIL,elite=select(0,'dropReward()V','addRelicToRewards','addEmeraldKey'),
                key=select(1,'claimReward()Z','KeyColor.GREEN','ObtainKeyEffect','Sozu'),pen_nib=select(2,'<init>()V','ICONST_0','counter:I'),
                wheel=select(3,'setupItemReward()V','Prayer Wheel','RewardItem.<init>'),fruit=select(4,get,'increaseMaxHp'),
                store=select(5,'buttonEffect(I)V','BIPUSH 20','BIPUSH 30','BIPUSH 40','getRandomPotion','loseGold'),
                bottled_skill=select(6,'onEquip()V','getSkills','gridSelectScreen'),bottled_power=select(7,'onEquip()V','getPowers','gridSelectScreen'))
if __name__=='__main__':write(HERE/'RETAIL.json',evidence())
