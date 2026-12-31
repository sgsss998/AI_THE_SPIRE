"""Check which already-owned items have no card-acquisition, deck-size, gold or health callback."""
from pathlib import Path
from zipfile import ZipFile
from experiments.common_relic193.pools import core_pools
from experiments.common_relic193.rules import relic_id
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.sa_calibration_round6.reference import sha,write

HERE=Path(__file__).resolve().parent
CALLBACKS=("onObtainCard(","onMasterDeckChange(","onGainGold(","onPlayerGainedGold(","onHeal(","onMaxHPChange(")


def main():
    assert sha(JAR)==RETAIL
    with ZipFile(JAR) as archive:
        names={Path(p).stem.lower():Path(p).stem for p in archive.namelist()
               if p.startswith("com/megacrit/cardcrawl/relics/") and "$" not in p and p.endswith(".class")}
    cards,_=core_pools()
    lookup={key:"relics."+names[title.replace(" ","").lower()] for key,title in cards.items() if title.replace(" ","").lower() in names}
    tables=dump(tuple(lookup.values()))
    excluded={"ECTOPLASM","BLOODY_IDOL","MARK_OF_THE_BLOOM","MAGIC_FLOWER","OMAMORI","DARKSTONE_PERIAPT","CERAMIC_FISH"}
    verified={}
    for key,name in lookup.items():
        table=tables[name]
        if (key not in excluded and any("relics.AbstractRelic.<init>" in s for s in table.get("<init>()V",[]))
                and not any(m.startswith(CALLBACKS) for m in table)):
            verified[key]=relic_id(key)
    assert "ICE_CREAM" in verified and "DU_VU_DOLL" not in verified
    write(HERE/"HELD_RELICS.json",dict(game_jar=RETAIL,excluded_callbacks=CALLBACKS,held=verified))
    print(len(verified),"inert on receipt of the curse")


if __name__=="__main__":
    main()
