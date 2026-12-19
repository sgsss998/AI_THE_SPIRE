"""Generate the burning Sentries' real drop and bind the selected permanent card and green key."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_elite_generation import original as original
from .source import HERE,files

def java():
    code=original.java_text()
    return original.replace(code,"        if(phase==3 || Settings.seed==null", """        if(phase>=2 && root!=null && AbstractDungeon.player!=null){
            JsonObject sample=new JsonObject();JsonArray keys=new JsonArray();keys.add(Settings.hasRubyKey);
            keys.add(Settings.hasEmeraldKey);keys.add(Settings.hasSapphireKey);sample.add("keys",keys);
            JsonArray selected=new JsonArray();int at=0;
            for(com.megacrit.cardcrawl.cards.AbstractCard card:AbstractDungeon.player.masterDeck.group){
                if(card.inBottleTornado){JsonArray one=new JsonArray();one.add(at);one.add(card.cardID);one.add(card.timesUpgraded);selected.add(one);}
                at++;
            }
            sample.add("bottled",selected);Files.write(root.resolve("assets-tmp"),sample.toString().getBytes("UTF-8"));
            Files.move(root.resolve("assets-tmp"),root.resolve("assets"),StandardCopyOption.REPLACE_EXISTING);
        }
        if(phase==3 || Settings.seed==null""")

def peer():
    text=original.peer_text()
    text=original.replace(text,"('CARD_REWARD','COMBAT_REWARD','MAP')","('CARD_REWARD','COMBAT_REWARD','GRID','MAP')")
    text=original.replace(text,"            if frame==last or probe:continue","""            snapshot=root/'assets'
            if not snapshot.exists():continue
            physical=json.loads(snapshot.read_bytes());frame.update(physical)
            if screen=='GRID':
                frame['offered']=[[x['id'],x['upgrades'],x.get('uuid')] for x in (ss.get('cards') or ss.get('grid') or [])]
            if any(x.get('label')=='green' for x in rows) and not frame['keys'][1]:continue
            if rows and rows[-1].get('label','').startswith('pickgrid'):
                if screen=='GRID':
                    if 'confirm' in commands and not rows[-1].get('confirmed'):
                        rows[-1]['confirmed']=True;print('confirm',flush=True)
                    continue
                if not frame['bottled']:continue
            if frame==last or probe:continue""")
    return original.replace(text,"            elif label.startswith('relic:'):", """            elif label.startswith('pickgrid'):
                if screen!='GRID' or not frame['offered']:return finish('failed',(label,frame))
                cmd='choose '+str(int(label[8:]))
            elif label.startswith('relic:'):""")

def run(branch):
    path=HERE/"INPUT_6170.json";d=files.read(path)
    order = ["green","relic:Bottled Tornado","pickgrid0"] if branch=="key_first" else ["relic:Bottled Tornado","pickgrid0","green"]
    cfg=dict(d["before"],seed=str(d["job"]["seed"]),streams=d["streams"],pools=d["pools"],burning=d["burning"],
             encounter="3 Sentries",monster="Sentry",enemy_count=3,choices=order+["ordinary","potion","card","take0"])
    def setup(root,display):
        (root/"start").write_text(json.dumps(dict(cfg,display=display)))
        return ["-Dr7.bowlpurse="+str(root)]
    with TemporaryDirectory() as td:
        root=Path(td);code=root/"ReturnedPurse.java";code.write_text(java());peer_file=root/"peer.py";peer_file.write_text(peer())
        result=original.native.run(d["job"]["seed"],"elite-bottle-"+branch,[code],peer_file,setup)
        result.update(input=files.sha(path),fixture=files.sha(code),controller=files.sha(peer_file))
    files.write(HERE/f"ORIGINAL_6170_{branch}.json",result)
    print(branch,result["status"],[(x["screen"],x.get("label"),x.get("bottled")) for x in result["rows"]],flush=True)

if __name__=="__main__":
    for branch in sys.argv[1:]:run(branch)
