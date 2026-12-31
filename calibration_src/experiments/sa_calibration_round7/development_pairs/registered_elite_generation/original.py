"""Generate Black Star's elite drops by winning a real controlled elite battle with the pre-kill streams."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_bowl_following import retail
from ..registered_looter_bowl import original as native
from .source import HERE, files

replace=retail.replace

def java_text():
    text=retail.java_text(False)
    text=replace(text,'AbstractDungeon.monsterList.clear();AbstractDungeon.monsterList.add("2 Fungi Beasts");',
                 'AbstractDungeon.eliteMonsterList.clear();AbstractDungeon.eliteMonsterList.add(plan.get("encounter").getAsString());')
    text=replace(text,'node.room=new MonsterRoom();','node.room=new MonsterRoomElite();node.hasEmeraldKey=plan.get("burning").getAsBoolean();')
    text=replace(text,'room.monsters.monsters.size()!=2','room.monsters.monsters.size()!=plan.get("enemy_count").getAsInt()')
    text=replace(text,'m.id.equals("FungiBeast")','m.id.equals(plan.get("monster").getAsString())')
    text=replace(text,'AbstractDungeon.treasureRng=stream', '''JsonObject pools=plan.getAsJsonObject("pools");
            AbstractDungeon.commonRelicPool=pool(pools,"common");
            AbstractDungeon.uncommonRelicPool=pool(pools,"uncommon");AbstractDungeon.rareRelicPool=pool(pools,"rare");
            AbstractDungeon.miscRng=stream(r.getAsJsonArray("misc"));AbstractDungeon.relicRng=stream(r.getAsJsonArray("relic"));
            if(!room.rewards.isEmpty())throw new IllegalStateException("Rewards present before victory");
            AbstractDungeon.treasureRng=stream''')
    text=replace(text,'    static Field field(','''    static java.util.ArrayList<String> pool(JsonObject pools,String name){
        java.util.ArrayList<String> a=new java.util.ArrayList<>();for(JsonElement v:pools.getAsJsonArray(name))a.add(v.getAsString());return a;
    }
    static Field field(''')
    return replace(text,'end.add("treasure",words', 'end.add("misc",words(AbstractDungeon.miscRng));end.add("relic",words(AbstractDungeon.relicRng));end.add("treasure",words')

def peer_text():
    peer=retail.peer_text(False)
    target="            elif label=='mask':"
    return replace(peer,target,"""            elif label.startswith('relic:'):
                wanted=label.split(':',1)[1]
                candidates=[j for j,r in enumerate(frame['rewards'] or []) if r['reward_type']=='RELIC' and r['relic']['id']==wanted]
                if len(candidates)!=1:return finish('failed',(label,frame))
                cmd='choose '+str(candidates[0])
            elif label=='green':
                j=next(j for j,r in enumerate(frame['rewards'] or []) if r['reward_type']=='EMERALD_KEY')
                cmd='choose '+str(j)
"""+target)

ENCOUNTERS={'GREMLIN_NOB':('Gremlin Nob','GremlinNob'),'SENTRY':('3 Sentries','Sentry'),'LAGAVULIN':('Lagavulin','Lagavulin')}

def run(i,branch):
    p=HERE/f'INPUT_{i}.json';data=files.read(p)
    encounter,monster=ENCOUNTERS[data['enemies'][0]]
    if branch=='generation':
        choices=['card','back']
    elif branch=='claims':
        choices=['ordinary']+['relic:'+k for k in data['drops']]
        if data['burning']:choices+=['green']
        if any(x['kind']=='POTION' for x in data['physical']):choices+=['potion']
        choices+=['card','take0']
    else:raise ValueError(branch)
    cfg=dict(data['before'],seed=str(data['job']['seed']),streams=data['streams'],pools=data['pools'],
             burning=data['burning'],encounter=encounter,monster=monster,enemy_count=len(data['enemies']),choices=choices)
    def prepare(folder,display):
        (folder/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(folder)]
    with TemporaryDirectory() as temp:
        d=Path(temp);java=d/'ReturnedPurse.java';peer=d/'peer.py'
        java.write_text(java_text());peer.write_text(peer_text())
        record=native.run(data['job']['seed'],f'elite-loot-{i}-{branch}',[java],peer,prepare)
        record.update(input=files.sha(p),peer=files.sha(peer),fixture=files.sha(java),branch=branch)
    files.write(HERE/f'ORIGINAL_{i}_{branch}.json',record)
    print(i,branch,record['rows'][0]['rewards'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[2:]):run(i,sys.argv[1])
