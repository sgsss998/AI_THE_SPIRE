"""Open the original campfire and press Dig, then keep or leave the actual generated relic."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from .source import HERE,files
from ..registered_boss_bell_gifts import original as boss
from ..registered_elite_generation import original as native

def java():
    text=boss.java()
    text=boss.replace(text,"AbstractDungeon.floorNum=17;","AbstractDungeon.floorNum=stats.get(3).getAsInt();")
    text=boss.replace(text,"        TreasureRoomBoss room=new TreasureRoomBoss();AbstractDungeon.getCurrMapNode().room=room;room.onPlayerEntry();\n        room.chest.open(false);room.chest.isOpen=true;", """
        JsonArray treasure=cfg.getAsJsonObject("streams").getAsJsonArray("treasure");
        Random t=new Random(1L);t.random.setState(Long.parseUnsignedLong(treasure.get(0).getAsString()),Long.parseUnsignedLong(treasure.get(1).getAsString()));
        t.counter=treasure.get(2).getAsInt();AbstractDungeon.treasureRng=t;
        JsonArray xy=cfg.getAsJsonArray("map_xy");
        com.megacrit.cardcrawl.map.MapRoomNode current=AbstractDungeon.map.get(xy.get(1).getAsInt()).get(xy.get(0).getAsInt());
        if(!(current.room instanceof com.megacrit.cardcrawl.rooms.RestRoom))throw new IllegalStateException("Registered coordinates did not contain a real campfire");
        AbstractDungeon.currMapNode=current;current.taken=true;AbstractDungeon.firstRoomChosen=true;
        com.megacrit.cardcrawl.rooms.RestRoom room=(com.megacrit.cardcrawl.rooms.RestRoom)current.room;
        AbstractDungeon.getCurrMapNode().room=room;AbstractDungeon.overlayMenu.proceedButton.hide();room.onPlayerEntry();
        """)
    return boss.replace(text,'out.add("pools",pools);','''Random rr=AbstractDungeon.relicRng;JsonArray relicRandom=new JsonArray();
        relicRandom.add(Long.toUnsignedString(rr.random.getState(0)));relicRandom.add(Long.toUnsignedString(rr.random.getState(1)));relicRandom.add(rr.counter);
        out.add("relic_rng",relicRandom);out.add("pools",pools);''')
def run(branch):
    src=HERE/"INPUT_6638.json";d=files.read(src);seed=d["job"]["seed"]
    def setup(root,display):
        (root/"plan").write_text(json.dumps(dict(d["before"],display=display,seed=seed,which=branch,streams=d["streams"])))
        return ["-Dr7.bell="+str(root)]
    with TemporaryDirectory() as td:
        code=Path(td)/"BellRoom.java";code.write_text(java());peer=HERE/"peer.py"
        out=native.native.run(seed,"shovel-campfire-"+branch,[code],peer,setup)
        out.update(input=files.sha(src),fixture=files.sha(code),peer=files.sha(peer),branch=branch)
    files.write(HERE/f"ORIGINAL_6638_{branch}.json",out);print(branch,[(x["screen"],x.get("label"),x["hp"],x["options"]) for x in out["rows"]],flush=True)
if __name__=="__main__":
    for b in sys.argv[1:]:run(b)
