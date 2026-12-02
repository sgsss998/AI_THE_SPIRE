"""Use the actual boss chest, Tiny House equip hook, original card offers and Sozu's blocked potion."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from .source import HERE,files,shared
from ..registered_boss_bell_gifts import original as bell
from ..registered_elite_generation import original as native

def java():
    code=bell.java()
    code=bell.replace(code,"        JsonObject inputs=cfg.getAsJsonObject",'''        JsonObject words=cfg.getAsJsonObject("streams");
        AbstractDungeon.cardRng=stream(words.getAsJsonArray("card"));AbstractDungeon.potionRng=stream(words.getAsJsonArray("potion"));
        AbstractDungeon.treasureRng=stream(words.getAsJsonArray("treasure"));
        java.lang.reflect.Field rare=AbstractDungeon.class.getDeclaredField("cardBlizzRandomizer");rare.setAccessible(true);rare.setInt(null,words.get("rarity").getAsInt());
        com.megacrit.cardcrawl.rooms.AbstractRoom.blizzardPotionMod=words.get("potion_chance").getAsInt();
        JsonObject inputs=cfg.getAsJsonObject'''.replace("JsonObject words","JsonObject houseStreams").replace("=stream(words.","=stream(houseStreams.").replace('words.get("rarity")','houseStreams.get("rarity")').replace('words.get("potion_chance")','houseStreams.get("potion_chance")'))
    code=bell.replace(code,"    static ArrayList<String> pool",'''    static Random stream(JsonArray a){
        Random r=new Random(1L);r.random.setState(Long.parseUnsignedLong(a.get(0).getAsString()),Long.parseUnsignedLong(a.get(1).getAsString()));
        r.counter=a.get(2).getAsInt();return r;
    }
    static JsonArray words(Random r){JsonArray a=new JsonArray();a.add(Long.toUnsignedString(r.random.getState(0)));a.add(Long.toUnsignedString(r.random.getState(1)));a.add(r.counter);return a;}
    static ArrayList<String> pool''')
    return bell.replace(code,'out.add("pools",pools);','''JsonObject streams=new JsonObject();streams.add("misc",words(misc));
            streams.add("card",words(AbstractDungeon.cardRng));streams.add("treasure",words(AbstractDungeon.treasureRng));streams.add("potion",words(AbstractDungeon.potionRng));
            java.lang.reflect.Field rare=AbstractDungeon.class.getDeclaredField("cardBlizzRandomizer");rare.setAccessible(true);streams.addProperty("rarity",rare.getInt(null));
            streams.addProperty("potion_chance",com.megacrit.cardcrawl.rooms.AbstractRoom.blizzardPotionMod);out.add("streams",streams);out.add("pools",pools);''')

def run(branch):
    p=HERE/"INPUT_5192.json";d=files.read(p);seed=d["job"]["seed"]
    actions=["house","potion","ordinary","card","take0","leave"] if branch=="all" else ["house","card","back","leave"]
    def setup(root,display):
        (root/"plan").write_text(json.dumps(dict(d["opening"],display=display,seed=seed,streams=d["streams"],actions=actions)))
        return ["-Dr7.bell="+str(root)]
    with TemporaryDirectory() as tmp:
        code=Path(tmp)/"BellRoom.java";code.write_text(java());peer=HERE/"peer.py"
        out=native.native.run(seed,"boss-sozu-house-"+branch,[code],peer,setup)
        out.update(input=files.sha(p),fixture=files.sha(code),peer=files.sha(peer),branch=branch)
    files.write(HERE/f"ORIGINAL_5192_{branch}.json",out)
    print(branch,[(r["screen"],r.get("cmd"),r["hp"],r["max_hp"],r["gold"]) for r in out["rows"]],flush=True)
if __name__=="__main__":
    for branch in sys.argv[1:]:run(branch)
