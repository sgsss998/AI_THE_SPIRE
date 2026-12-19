import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from .capture import HERE,io
from ..registered_looter_bowl import original as live
from ..registered_bowl_following import retail as prior

PATHS={
    'bowl':['ordinary','potion','try0','card','try0','back','card','bowl','drop0','leave'],
    'deadly':['card','take0','potion','ordinary','leave'],
    'finisher':['potion','card','drop0','take1','ordinary','leave'],
    'slash':['ordinary','card','take2','leave'],
    'skip':['leave'],
    'without_ectoplasm':['ordinary','leave']}


def java():
    t=prior.java_text(False)
    t=prior.replace(t,'phase=1;AbstractDungeon.floorNum','''phase=1;AbstractDungeon.actNum=1;
            CardCrawlGame.dungeon=new com.megacrit.cardcrawl.dungeons.TheCity(p,new java.util.ArrayList<String>());
            AbstractDungeon.actNum=2;AbstractDungeon.floorNum''')
    t=prior.replace(t,'monsterList.add("2 Fungi Beasts")','monsterList.add("Shell Parasite")')
    t=prior.replace(t,'room.monsters.monsters.size()!=2','room.monsters.monsters.size()!=1')
    t=prior.replace(t,'!m.id.equals("FungiBeast")','!(m instanceof com.megacrit.cardcrawl.monsters.city.ShelledParasite)')
    t=prior.replace(t,'p.hand.group.add(CardLibrary.getCopy("Dagger Spray"))','p.hand.group.add(CardLibrary.getCopy("Strike_G"))')
    return prior.replace(t,'Files.write(root.resolve("generated")','''end.addProperty("actor",room.monsters.monsters.get(0).id);
            end.addProperty("enemy_hp",room.monsters.monsters.get(0).currentHealth);
            end.addProperty("act",AbstractDungeon.actNum);
            Files.write(root.resolve("generated")''')


def peer():return live.controls()


def run(name):
    dest=HERE/('ORIGINAL_'+name+'.json')
    if dest.exists():raise FileExistsError(dest)
    c=io.read(HERE/'CASE.json')
    held=[r for r in c['held'] if not(name=='without_ectoplasm' and r[0]=='Ectoplasm')]
    cfg=dict(c,seed=str(c['job']['seed']),streams=c['words'],held=held,choices=PATHS[name])
    def prepare(folder,display):
        (folder/'start').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.bowlpurse='+str(folder)]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);src=folder/'ReturnedPurse.java';ctl=folder/'peer.py';src.write_text(java());ctl.write_text(peer())
        r=live.run(c['job']['seed'],'city-bowl-ecto-'+name,[src],ctl,prepare);r.update(native_jar=r['source'],source=io.sha(HERE/'CASE.json'),java=io.sha(src),peer=io.sha(ctl))
    r.update(held=held,plan=PATHS[name]);io.write(dest,r);print(name,r['rows'][0]['options'],r['rows'][-1]['gold'],flush=True)


if __name__=='__main__':
    for name in sys.argv[1:] or PATHS:run(name)
