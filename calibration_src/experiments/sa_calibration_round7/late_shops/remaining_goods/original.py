from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,read,write

HERE=Path(__file__).parent
def run():
    assert sha(JAR)==RETAIL
    classes=('relics.BottledFlame','relics.BottledLightning','relics.BottledTornado','relics.Omamori','relics.PotionBelt','cards.CardGroup','shop.StoreRelic')
    d=dump(classes)
    out={}
    for cls,restriction,flag in zip(classes[:3],('getAttacks','getSkills','getPowers'),('inBottleFlame','inBottleLightning','inBottleTornado')):
        equip=d[cls]['onEquip()V'];update=d[cls]['update()V']
        assert any(restriction in line for line in equip) and any('GridCardSelectScreen.open' in line for line in equip)
        assert any('selectedCards' in line for line in update) and any(flag in line for line in update)
        out[cls]={'open':equip,'bind':update}
    belt=d['relics.PotionBelt']['onEquip()V']
    assert sum('PotionSlot.<init>' in l for l in belt)==2
    charge=d['relics.Omamori']['<init>()V'];assert any('ICONST_2' in a and '.counter:I' in b for a,b in zip(charge,charge[1:]))
    out.update(belt=belt,initial_curse_charges=charge,retail_sale=d['shop.StoreRelic']['purchaseRelic()V'])
    write(HERE/'ORIGINAL.json',dict(jar=RETAIL,rules=out,prior_original=sha(HERE.parents[1]/'linked_loot/ORIGINAL.json')))

if __name__=='__main__':run()
