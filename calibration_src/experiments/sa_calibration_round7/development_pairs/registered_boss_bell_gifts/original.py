"""Reopen the genuine boss chest with the original potion belt, relic pools and upgrade stream."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from .source import HERE,earlier,files,CASES
from ..registered_boss_relic_offers import original as base
from ..registered_bowl_following.retail import replace

def java():
    text=(earlier.HERE/"BellRoom.java").read_text()
    text=replace(text,"        JsonArray keys=cfg.getAsJsonArray",'''        for(int j=0;j<p.potionSlots;j++){
            String name=cfg.getAsJsonArray("belt").get(j).getAsString();
            if(!name.equals("Potion Slot"))p.obtainPotion(j,com.megacrit.cardcrawl.helpers.PotionHelper.getPotion(name));
        }
        AbstractDungeon.miscRng=new Random(Settings.seed+AbstractDungeon.floorNum);
        JsonArray keys=cfg.getAsJsonArray''')
    return replace(text,'            out.add("pools",pools);','''            Random misc=AbstractDungeon.miscRng;JsonArray m=new JsonArray();m.add(Long.toUnsignedString(misc.random.getState(0)));
            m.add(Long.toUnsignedString(misc.random.getState(1)));m.add(misc.counter);out.add("misc",m);out.add("pools",pools);''')

def peer():
    text=(earlier.HERE/"peer.py").read_text()
    text=replace(text,";attempted=False",";attempted=False;discarded=False")
    text=replace(text,"tip=obj.get('dismiss')","tip=obj.get('dismiss'),misc=obj['misc']")
    return replace(text,"            if stage=='boss':","""            if discarded and last['belt'][0][0]!='Potion Slot':continue
            if not discarded and cfg['drop_stage']==stage:
                due=(ui=='GRID' and stage=='curse') or (ui=='COMBAT_REWARD' and stage=='gifts')
                if not due:continue
                if 'potion' not in rights or not last['belt'][0][2]:return save('failed',('potion not discardable',last))
                cmd='potion discard 0';label='discard potion';discarded=True
            elif stage=='boss':""")

def run(i,plan):
    p=HERE/f"INPUT_{i}.json";d=files.read(p);j=d["job"]["seed"]
    order=[2,0,1] if plan=="all" else []
    def setup(root,display):
        cfg=dict(d["opening"],display=display,seed=j,order=order,warn=plan=="skip",
                 drop_stage=("curse" if i==6102 else "gifts") if plan=="skip" else "")
        (root/"plan").write_text(json.dumps(cfg))
        return ["-Dr7.bell="+str(root)]
    with TemporaryDirectory() as td:
        fixture=Path(td)/"BellRoom.java";fixture.write_text(java());controller=Path(td)/"peer.py";controller.write_text(peer())
        out=base.live.run(j,f"new-bell-{i}-{plan}",[fixture],controller,setup)
        out.update(input=files.sha(p),peer=files.sha(controller),fixture=files.sha(fixture),order=order,warn=plan=="skip")
    out.pop("last",None)
    files.write(HERE/f"ORIGINAL_{i}_{plan}.json",out)
    print(i,plan,[(x["screen"],x.get("label"),x["stats"]) for x in out["rows"]],flush=True)
if __name__=="__main__":
    for i in map(int,sys.argv[2:]):
        run(i,sys.argv[1])
