"""Finish original regular-room fights and compare two independent ways of collecting the Singing Bowl rewards."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_bowl_following import retail
from ..registered_looter_bowl import original as template
from .source import HERE,files
replace=retail.replace
NAMES={'SPIKE_SLIME_M':'SpikeSlime_M','ACID_SLIME_M':'AcidSlime_M','JAW_WORM':'JawWorm','LOOTER':'Looter','BLUE_SLAVER':'SlaverBlue'}

def java():
    code=retail.java_text(False)
    code=replace(code,'p.hand.size()==7','p.hand.size()>=5')
    start=code.index('            if(room.monsters.monsters.size()!=2)');end=code.index('            p.hand.clear();',start)
    code=code[:start]+'''            JsonArray foes=plan.getAsJsonArray("actors");room.monsters.monsters.clear();
            for(int j=0;j<foes.size();j++){
                JsonObject x=foes.get(j).getAsJsonObject();
                Class<?> type=Class.forName("com.megacrit.cardcrawl.monsters.exordium."+x.get("cls").getAsString());
                com.megacrit.cardcrawl.monsters.AbstractMonster m=(com.megacrit.cardcrawl.monsters.AbstractMonster)type.getConstructor(float.class,float.class).newInstance(-180f+160f*j,0f);
                room.monsters.monsters.add(m);
                if(m instanceof Looter)field(Looter.class,"stolenGold").setInt(m,x.get("stolen").getAsInt());
            }
            room.monsters.init();
            for(int j=0;j<foes.size();j++){
                com.megacrit.cardcrawl.monsters.AbstractMonster m=room.monsters.monsters.get(j);
                if(!foes.get(j).getAsJsonObject().get("alive").getAsBoolean()){
                    m.currentHealth=0;m.isDying=true;m.isDead=true;m.powers.clear();m.hideHealthBar();
                }else {m.currentHealth=1;m.currentBlock=0;m.healthBarUpdatedEvent();}
            }
            if(!room.rewards.isEmpty())throw new IllegalStateException("Original room already holds rewards");
'''+code[end:]
    code=replace(code,'AbstractDungeon.treasureRng=stream', 'AbstractDungeon.miscRng=stream(r.getAsJsonArray("misc"));AbstractDungeon.treasureRng=stream')
    code=replace(code,'end.add("treasure",words','end.add("misc",words(AbstractDungeon.miscRng));end.add("treasure",words')
    return replace(code,'AbstractRoom.blizzardPotionMod=r.get("potion_chance").getAsInt();return;',
                   'AbstractRoom.blizzardPotionMod=r.get("potion_chance").getAsInt();Files.write(root.resolve("finish-card"),new byte[]{1});return;')
def peer():
    text=retail.peer_text(False)
    text=replace(text,"hand!=['Dagger Spray']","('Dagger Spray' not in hand or not (root/'finish-card').exists())")
    return replace(text,"cmd='play 1'","cmd='play '+str(hand.index('Dagger Spray')+1)")
def run(i,branch):
    p=HERE/f'INPUT_{i}.json';d=files.read(p);drops=[x['kind'] for x in d['physical']]
    choices=['ordinary']
    if drops.count('GOLD')==2:choices+=['returned']
    if 'POTION' in drops:choices+=['potion']
    choices+=['card','bowl' if branch=='bowl' else 'take0']
    if branch=='bowl':choices=[*choices[1:],choices[0]]
    actors=[dict(cls=NAMES[x['id']],alive=x['hp']>0,stolen=d['purses'][j]) for j,x in enumerate(d['actors'])]
    cfg=dict(d['pre'],seed=str(d['job']['seed']),actors=actors,streams=d['streams'],choices=choices)
    def setup(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(root)]
    with TemporaryDirectory() as temp:
        td=Path(temp);javafile=td/'ReturnedPurse.java';javafile.write_text(java());controller=td/'peer.py';controller.write_text(peer())
        got=template.run(d['job']['seed'],f'bowl-purses-{i}-{branch}',[javafile],controller,setup)
        got.update(input=files.sha(p),fixture=files.sha(javafile),controller=files.sha(controller))
    files.write(HERE/f'ORIGINAL_{i}_{branch}.json',got);print(i,branch,got['rows'][0]['rewards'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[2:]):run(i,sys.argv[1])
