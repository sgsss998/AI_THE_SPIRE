"""Record the original object transfer, shop price algorithm, and Silent potion pool sources."""
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import read,write,sha
HERE=Path(__file__).parent

def run():
    assert sha(JAR)==RETAIL
    wanted={'shop.StorePotion':('purchasePotion(',),'shop.ShopScreen':('getNewPrice(Lcom/megacrit/cardcrawl/shop/StorePotion;', 'applyDiscountToRelic(', 'purchasePurge('),
        'dungeons.AbstractDungeon':('returnRandomPotion(',),'helpers.PotionHelper':('getRandomPotion(','getPotions('),'potions.AbstractPotion':('getPrice(',),
        'relics.WingBoots':('<init>(',),'relics.Waffle':('onEquip(',),'relics.HappyFlower':('onEquip(',)}
    raw=dump(tuple(wanted))
    methods={c:{k:v for k,v in raw[c].items() if k.startswith(rules)} for c,rules in wanted.items()}
    assert all(methods.values())
    purchase=methods['shop.StorePotion']['purchasePotion()V']
    assert any('obtainPotion' in l for l in purchase) and any('loseGold' in l for l in purchase)
    assert any('returnRandomPotion' in l for l in purchase) and any('ShopScreen.getNewPrice' in l for l in purchase)
    rng=methods['dungeons.AbstractDungeon']['returnRandomPotion()Lcom/megacrit/cardcrawl/potions/AbstractPotion;']
    assert any('returnRandomPotion' in l or 'PotionHelper.getRandomPotion' in l for l in rng)
    pool=read(HERE.parents[2]/'shop_range/followup/ORIGINAL.json')
    write(HERE/'ORIGINAL.json',dict(jar=RETAIL,methods=methods,ordered_potions=pool['ordered'],source_pool_sha=sha(HERE.parents[2]/'shop_range/followup/ORIGINAL.json'),
         observations='Retail purchase first obtains the old bottle, debits its original price and overwrites the same shelf object with returnRandomPotion and the new quoted price; the original shop flag is not set sold on this branch.'))
if __name__=='__main__':run()
