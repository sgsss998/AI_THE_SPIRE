"""Read original linked chest, relic, and prior live single-thief receipts."""
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import sha,read,write
from . import survey


def evidence():
    names=('relics.BottledFlame','relics.PotionBelt','relics.Courier','relics.InkBottle','relics.Sundial','relics.BloodVial','relics.MercuryHourglass','cards.CardGroup')
    d=dump(names);assert sha(JAR)==RETAIL
    flame=d[names[0]];belt=d[names[1]]['onEquip()V']
    equip=flame['onEquip()V'];turned=flame['update()V']
    assert any('getPurgeableCards' in line or 'getAttacks' in line for line in equip)
    assert any('GridCardSelectScreen.open' in line for line in equip)
    assert any('selectedCards' in line for line in turned) and any('.inBottleFlame' in line for line in turned)
    assert any('AbstractPlayer.potionSlots' in line for line in belt) and any('PotionSlot.<init>' in line for line in belt)
    counters={name:[line for lines in d[name].values() for line in lines if '.counter:' in line][:4] for name in names[3:5]}
    chest_file=survey.HERE.parents[1]/'treasure_reward_640/RULES.json'
    previous=survey.HERE.parent/'combat_edges/boss_purse/RESULT.json'
    assert read(chest_file)['retail_jar']==RETAIL
    return dict(original_game=RETAIL,existing_headless_chest_and_key=sha(chest_file),original_thief_archive=sha(previous),
                bottle_eligible_and_grid=[l for l in equip if 'getAttacks' in l or 'getPurgeableCards' in l or 'GridCardSelectScreen.open' in l],
                set_card_instance=[l for l in turned if 'selectedCards' in l or '.inBottleFlame' in l],
                extra_slots=[l for l in belt if 'potionSlots' in l or 'PotionSlot.<init>' in l],original_relic_counters=counters)

if __name__=='__main__':write(survey.HERE/'ORIGINAL.json',evidence())
