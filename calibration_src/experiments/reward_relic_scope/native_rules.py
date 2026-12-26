"""Read retail class definitions without loading or starting the game."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from experiments.policy_neow_opening.verify import ARCHIVE, ROOT

CLASSES = dict(FUSION_HAMMER="FusionHammer", BLACK_STAR="BlackStar", HOVERING_KITE="HoveringKite",
               SNECKO_SKULL="SneckoSkull", COFFEE_DRIPPER="CoffeeDripper", NEOWS_LAMENT="NeowsLament",
               ICE_CREAM="IceCream", BIRD_FACED_URN="BirdFacedUrn", KUNAI="Kunai")
# Every method other than construction, copy, display text and class initialization is reviewed.
HOOKS = dict(FusionHammer={"onEquip","onUnequip","canUseCampfireOption"}, BlackStar={"onEnterRoom","onVictory"},
             HoveringKite={"atTurnStart","onManualDiscard"}, SneckoSkull=set(),
             CoffeeDripper={"onEquip","onUnequip","canUseCampfireOption"}, NeowsLament={"atBattleStart","setCounter"},
             IceCream=set(), BirdFacedUrn={"onUseCard"}, Kunai={"atTurnStart","onUseCard","onVictory"})


def literals(data):
    """Resolve CONSTANT_String entries only, ignoring type names/UTF8 source filenames."""
    i, index, end = 10, 1, int.from_bytes(data[8:10],"big")
    utf, pointers = {}, []
    size = {3:4,4:4,5:8,6:8,7:2,8:2,9:4,10:4,11:4,12:4,15:3,16:2,17:4,18:4,19:2,20:2}
    while index < end:
        tag = data[i]
        i += 1
        if tag == 1:
            n = int.from_bytes(data[i:i+2],"big")
            utf[index] = data[i+2:i+2+n]
            i += n+2
        else:
            if tag == 8: pointers.append(int.from_bytes(data[i:i+2],"big"))
            i += size[tag]
        index += 2 if tag in (5,6) else 1
    return {utf[p] for p in pointers}


def rules():
    home = ROOT/"native_runtime/compact_native_004/game"
    jar = home/"desktop-1.0.jar"
    prefix = "com.megacrit.cardcrawl."
    paths = ["relics."+n for n in HOOKS] + ["rooms.MonsterRoomElite#dropReward"]
    cmd = [str(home/"jre/bin/java"),"-cp",str(ARCHIVE/"oracle_work/tools/classes") + ":" + str(home/"ModTheSpire.jar"),
           "DumpNativeBytecode",str(jar),*(prefix+p for p in paths)]
    output = subprocess.run(cmd,text=True,capture_output=True,check=True).stdout
    blocks = {a.splitlines()[0].rsplit(".",1)[-1]:a for a in output.split("CLASS ")[1:]}
    ret = {}
    with ZipFile(jar) as z:
        ids = {}
        for name in HOOKS:
            block = blocks[name]
            methods = set(re.findall(r"^METHOD ([^(]+)",block,re.M))
            methods -= {"<init>","<clinit>","makeCopy","getUpdatedDescription","setDescription","updateDescription"}
            assert methods == HOOKS[name]
            rid = re.search(r"^1: LDC (.+)$",block,re.M)[1]
            ids[rid.encode()] = name
            rel = prefix.replace(".","/")+"relics/"+name+".class"
            ret[name] = dict(native_id=rid,methods=sorted(methods),sha256=sha256(z.read(rel)).hexdigest(),direct_id_references=[])
        for path in z.namelist():
            if path.startswith("com/megacrit/cardcrawl/") and path.endswith(".class"):
                matches = literals(z.read(path)) & set(ids)
                short = path.removeprefix("com/megacrit/cardcrawl/").removesuffix(".class")
                for key in matches:
                    if short != "relics/"+ids[key]:
                        ret[ids[key]]["direct_id_references"].append(short)
        for name, row in ret.items():
            row["direct_id_references"].sort()
            allowed = {"BlackStar":["rooms/MonsterRoomElite"], "SneckoSkull":["actions/common/ApplyPowerAction"],
                       "IceCream":["core/EnergyManager"]}.get(name, [])
            assert row["direct_id_references"] == allowed
    elite = blocks["MonsterRoomElite"]
    assert "LDC Black Star" in elite and "MonsterRoomElite.addNoncampRelicToRewards" in elite
    assert "INSTANCEOF com.megacrit.cardcrawl.rooms.MonsterRoomElite" in blocks["BlackStar"]
    return ret


if __name__ == "__main__":
    for n,v in rules().items(): print(n,v["direct_id_references"])
