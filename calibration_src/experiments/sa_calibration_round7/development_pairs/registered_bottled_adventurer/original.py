"""Run the original search, the three enemies and the reward, keeping the existing physical bottled attack."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_adventurer_rewards import original as base
from .source import HERE,files

def java():
    t=base.java()
    t=base.replace(t,'(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+h.get(0).getAsString()).newInstance()','RelicLibrary.getRelic(h.get(0).getAsString()).makeCopy()')
    t=base.replace(t,'item.counter=h.get(1).getAsInt()-1','item.counter=h.get(1).getAsInt()')
    t=base.replace(t,'(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+c.get(0).getAsString()).newInstance()','RelicLibrary.getRelic(c.get(0).getAsString()).makeCopy()')
    t=base.replace(t,'setCounter(c.get(1).getAsInt()-1)','setCounter(c.get(1).getAsInt())')
    fn='''    static void bind(AbstractPlayer p,JsonObject input){
        int j=input.getAsJsonArray("bottled").get(0).getAsInt();
        com.megacrit.cardcrawl.cards.AbstractCard c=p.masterDeck.group.get(j);c.inBottleFlame=true;
        ((com.megacrit.cardcrawl.relics.BottledFlame)p.getRelic("Bottled Flame")).card=c;
    }
'''
    t=base.replace(t,'    static Field field(',fn+'    static Field field(')
    t=base.replace(t,'            JsonObject pools=saved.getAsJsonObject','''            p.masterDeck.clear();
            for(JsonElement el:saved.getAsJsonArray("deck")){JsonArray c=el.getAsJsonArray();p.masterDeck.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));}
            bind(p,saved);
            JsonObject pools=saved.getAsJsonObject''')
    t=base.replace(t,'            JsonArray belt=plan.getAsJsonArray','            bind(p,plan);JsonArray belt=plan.getAsJsonArray')
    t=base.replace(t,'        if(phase==3 || Settings.seed==null','''        if(phase>=2 && root!=null && AbstractDungeon.player!=null){
            AbstractPlayer a=AbstractDungeon.player;int idx=a.masterDeck.group.indexOf(((com.megacrit.cardcrawl.relics.BottledFlame)a.getRelic("Bottled Flame")).card);
            if(idx<0||!a.masterDeck.group.get(idx).inBottleFlame)throw new IllegalStateException("Detached bottled card");
            JsonArray physical=new JsonArray();physical.add(idx);physical.add(a.masterDeck.group.get(idx).cardID);
            Files.write(root.resolve("bottled-tmp"),physical.toString().getBytes("UTF-8"));Files.move(root.resolve("bottled-tmp"),root.resolve("bottled"),StandardCopyOption.REPLACE_EXISTING);
        }
        if(phase==3 || Settings.seed==null''')
    return t

def run(plan):
    path=HERE/'INPUT_3934.json';d=files.read(path)
    choices=['ordinary','relic:Darkstone Periapt','potion','card','take0'] if plan=='relic' else ['card','back','potion','ordinary','card','take2','relic:Darkstone Periapt']
    cfg=dict(d['pre_kill'],seed=str(d['job']['seed']),search=d['search'],encounter='3 Sentries',monster='Sentry',enemy_count=3,choices=choices)
    def setup(folder,display):
        (folder/'start').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.bowlpurse='+str(folder)]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);code=folder/'ReturnedPurse.java';controller=folder/'peer.py';code.write_text(java())
        controller.write_text(base.replace(base.peer(),'            if frame==last or probe:continue','            if not (root/"bottled").exists():continue\n            frame["bottled"]=json.loads((root/"bottled").read_bytes())\n            if frame==last or probe:continue'))
        r=base.elite.native.run(d['job']['seed'],'bottled-adventurer-'+plan,[code],controller,setup)
        r.update(input=files.sha(path),fixture=files.sha(code),controller=files.sha(controller))
    files.write(HERE/f'ORIGINAL_3934_{plan}.json',r);print(plan,r['event'],r['rows'][0]['bottled'],flush=True)
if __name__=='__main__':
    for mode in sys.argv[1:]:run(mode)
