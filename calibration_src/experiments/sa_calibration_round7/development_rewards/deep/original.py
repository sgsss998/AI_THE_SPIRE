from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,write
from .verify import HERE

def evidence():
    assert sha(JAR)==RETAIL
    stone='events.beyond.SensoryStone'
    reward='rewards.RewardItem'
    dungeon='dungeons.AbstractDungeon'
    cursed='relics.CursedKey'
    chest='rewards.chests.AbstractChest'
    methods=dump((stone,reward,dungeon,cursed,chest,'relics.BustedCrown','relics.QuestionCard','relics.InkBottle'))
    branch=methods[stone]['buttonEffect(I)V'];create=methods[stone]['reward(I)V']
    assert sum('SensoryStone.reward(' in x for x in branch)==4
    assert sum('DamageType.HP_LOSS' in x for x in branch)==2
    assert [branch[i-1].split(': ')[1] for i,x in enumerate(branch) if 'DamageType.HP_LOSS' in x]==['ICONST_5','BIPUSH 10']
    assert any('CardColor.COLORLESS' in x for x in create) and any('addCardReward' in x for x in create)
    make=methods[reward]['<init>(Lcom/megacrit/cardcrawl/cards/AbstractCard$CardColor;)V']
    width=methods[dungeon]['getColorlessRewardCards()Ljava/util/ArrayList;']
    assert any('getColorlessRewardCards' in x for x in make) and any('changeNumberOfCardsInReward' in x for x in width)
    hook=next(v for k,v in methods[cursed].items() if k.startswith('onChestOpen('))
    assert any('returnRandomCurse' in x for x in hook)
    return dict(retail=RETAIL,costs=[0,5,10],bundles=[1,2,3],colorless_creation=create,width_hooks=[x for x in width if 'changeNumber' in x],
                broken_crown=methods['relics.BustedCrown']['changeNumberOfCardsInReward(I)I'],question_card=methods['relics.QuestionCard']['changeNumberOfCardsInReward(I)I'],
                ink_counter=[x for x in methods['relics.InkBottle']['<init>()V'] if 'counter' in x],
                cursed_key=hook,card_lookup=next(ls for k,ls in methods[dungeon].items() if k=='returnRandomCurse()Lcom/megacrit/cardcrawl/cards/AbstractCard;'))
if __name__=='__main__':write(HERE/'RETAIL.json',evidence())
