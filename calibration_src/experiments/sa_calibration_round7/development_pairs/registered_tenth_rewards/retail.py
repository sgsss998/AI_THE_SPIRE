"""Let two actual Act II thieves drop a purse through die/escape; sample their separate pockets."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from .capture import HERE,io
from ..registered_looter_bowl import original as template
from ..registered_bowl_following.retail import replace

BRANCHES={
    'bowl':(1,None,['returned','ordinary','card','back','card','bowl','try0','drop0','leave']),
    'card':(1,None,['card','try0','take0','ordinary','returned','leave']),
    'pass':(1,None,['leave']),
    'asymmetric_mugger':(1,[60,20],['returned','ordinary','leave']),
    'asymmetric_looter':(0,[60,20],['returned','ordinary','leave']),
}


def source():
    text=(template.HERE/'ReturnedPurse.java').read_text()
    text=replace(text,'phase=1;AbstractDungeon.floorNum', '''phase=1;AbstractDungeon.actNum=1;
            CardCrawlGame.dungeon=new com.megacrit.cardcrawl.dungeons.TheCity(p,new java.util.ArrayList<String>());
            AbstractDungeon.actNum=2;AbstractDungeon.floorNum''')
    text=replace(text,'monsterList.add("Looter")','monsterList.add("2 Thieves")')
    i=text.index('            Looter thief=');j=text.index('            phase=2;',i)
    text=text[:i]+'''            if(room.monsters.monsters.size()!=2 || !(room.monsters.monsters.get(0) instanceof Looter) ||
                !(room.monsters.monsters.get(1) instanceof com.megacrit.cardcrawl.monsters.city.Mugger))
                throw new IllegalStateException("Wrong Two Thieves room");
'''+text[j:]
    i=text.index('            field(Looter.class,');j=text.index('            p.hand.clear()',i)
    text=text[:i]+'''            for(int slot=0;slot<2;slot++) {
                com.megacrit.cardcrawl.monsters.AbstractMonster m=room.monsters.monsters.get(slot);
                field(m.getClass(),"stolenGold").setInt(m,plan.getAsJsonArray("pockets").get(slot).getAsInt());
                m.currentHealth=slot==plan.get("victim").getAsInt()?1:13;
                m.currentBlock=0;
                m.setMove((byte)3,com.megacrit.cardcrawl.monsters.AbstractMonster.Intent.ESCAPE);
                m.createIntent();m.healthBarUpdatedEvent();
            }
'''+text[j:]
    return replace(text,'Files.write(root.resolve("generated")','''JsonArray actors=new JsonArray();
            for(com.megacrit.cardcrawl.monsters.AbstractMonster m:room.monsters.monsters) {
                JsonObject actor=new JsonObject();actor.addProperty("id",m.id);actor.addProperty("hp",m.currentHealth);
                actor.addProperty("escaping",m.isEscaping);actor.addProperty("dead",m.isDead);
                actor.addProperty("pocket",field(m.getClass(),"stolenGold").getInt(m));actors.add(actor);
            }
            end.add("actors",actors);end.addProperty("act",AbstractDungeon.actNum);
            Files.write(root.resolve("generated")''')


def peer():
    s=template.controls()
    i=s.index("                hand=[c['id'] for c in combat.get('hand',[])]\n");j=s.index("                if item not in event:",i)
    return s[:i]+'''                hand=[c['id'] for c in combat.get('hand',[])]
                enemies=combat.get('monsters',[])
                if screen!='NONE' or len(enemies)!=2:continue
                victim=cfg['victim']
                if hand==['Strike_G'] and not event and 'play' in commands:cmd='play 1 '+str(victim)
                elif event and not enemies[victim]['current_hp'] and 'end' in commands:cmd='end'
                else:continue
                item=dict(page=screen,enemies=[[m['id'],m['current_hp'],m['intent']] for m in enemies],cmd=cmd)
'''+s[j:]


def run(name):
    dest=HERE/('ORIGINAL_'+name+'.json')
    if dest.exists():raise FileExistsError(dest)
    c=io.read(HERE/'CASE.json');victim,pockets,steps=BRANCHES[name]
    cfg=dict(c,seed=str(c['job']['seed']),streams=c['words'],pockets=c['purse_source'][3] if pockets is None else pockets,victim=victim,choices=steps)
    def prepare(folder,display):
        (folder/'start').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.bowlpurse='+str(folder)]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);java=folder/'ReturnedPurse.java';driver=folder/'peer.py';java.write_text(source());driver.write_text(peer());compile(driver.read_text(),'peer.py','exec')
        r=template.run(c['job']['seed'],'tenth-thieves-'+name,[java],driver,prepare);r.update(original_jar=r['source'],source=io.sha(HERE/'CASE.json'),java=io.sha(java),peer=io.sha(driver))
    r.update(victim=victim,pockets=cfg['pockets'],plan=steps);io.write(dest,r)
    print(name,r['event'],r['rows'][0]['rewards'],r['rows'][-1]['screen'],flush=True)

if __name__=='__main__':
    for name in sys.argv[1:] or BRANCHES:run(name)
