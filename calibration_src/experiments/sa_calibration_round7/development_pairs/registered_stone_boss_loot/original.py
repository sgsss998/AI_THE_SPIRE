"""Generate rare cards and the A20 purse in the original boss room, then follow proceed into the chest."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from ..registered_bowl_following import retail
from ..registered_looter_bowl import original as native
from .source import HERE,files

replace=retail.replace

def java(is_guardian):
    code=retail.java_text(True)
    if not is_guardian:code=code.replace('"The Guardian"','"Slime Boss"')
    code=replace(code,'p.hand.size()==7','p.hand.size()>=5')
    start=code.index('            if(room.monsters.monsters.size()!=1)');end=code.index('            p.hand.clear();',start)
    if is_guardian:
        body='''            if(room.monsters.monsters.size()!=1 || !room.monsters.monsters.get(0).id.equals("TheGuardian"))throw new IllegalStateException("Wrong boss");
            com.megacrit.cardcrawl.monsters.AbstractMonster m=room.monsters.monsters.get(0);JsonObject pos=plan.getAsJsonArray("actors").get(0).getAsJsonObject();
            m.maxHealth=pos.get("max").getAsInt();m.currentHealth=pos.get("hp").getAsInt();m.currentBlock=0;m.healthBarUpdatedEvent();
            m.powers.clear();m.powers.add(new com.megacrit.cardcrawl.powers.PoisonPower(m,p,pos.getAsJsonObject("powers").get("POISON").getAsInt()));
            int which=plan.getAsJsonArray("bottles").get(0).getAsInt();
            com.megacrit.cardcrawl.cards.AbstractCard marked=p.masterDeck.group.get(which);marked.inBottleTornado=true;
            ((com.megacrit.cardcrawl.relics.BottledTornado)p.getRelic("Bottled Tornado")).card=marked;
'''
    else:
        body='''            if(room.monsters.monsters.size()!=1 || !room.monsters.monsters.get(0).id.equals("SlimeBoss"))throw new IllegalStateException("Wrong boss");
            JsonArray actors=plan.getAsJsonArray("actors");room.monsters.monsters.clear();
            for(int j=0;j<actors.size();j++){
                String id=actors.get(j).getAsJsonObject().get("id").getAsString().equals("SPIKE_SLIME_M")?"SpikeSlime_M":"AcidSlime_M";
                Class<?> cls=Class.forName("com.megacrit.cardcrawl.monsters.exordium."+id);
                room.monsters.monsters.add((com.megacrit.cardcrawl.monsters.AbstractMonster)cls.getConstructor(float.class,float.class).newInstance(-200f+130f*j,0f));
            }
            room.monsters.init();
            for(int j=0;j<actors.size();j++){
                com.megacrit.cardcrawl.monsters.AbstractMonster m=room.monsters.monsters.get(j);
                int hp=actors.get(j).getAsJsonObject().get("hp").getAsInt();m.currentHealth=hp;m.currentBlock=0;m.healthBarUpdatedEvent();
                if(hp==0){m.isDead=true;m.isDying=true;m.powers.clear();m.hideHealthBar();}
            }
'''
    code=code[:start]+body+code[end:]
    code=replace(code,'p.hand.group.add(CardLibrary.getCopy("Strike_G"))','p.hand.group.add(CardLibrary.getCopy("Dagger Spray"))')
    code=replace(code,'JsonObject r=plan.getAsJsonObject("streams");','if(!room.rewards.isEmpty())throw new IllegalStateException("Existing reward");JsonObject r=plan.getAsJsonObject("streams");AbstractDungeon.miscRng=stream(r.getAsJsonArray("misc"));')
    code=replace(code,'end.add("treasure",words','end.add("misc",words(AbstractDungeon.miscRng));end.add("treasure",words')
    return replace(code,'AbstractRoom.blizzardPotionMod=r.get("potion_chance").getAsInt();return;',
                   'AbstractRoom.blizzardPotionMod=r.get("potion_chance").getAsInt();Files.write(root.resolve("finish"),new byte[]{1});return;')

def controller(guardian):
    text=retail.peer_text(True);hook="                if screen!='NONE' or 'play' not in commands or hand!=['Strike_G']:continue"
    if guardian:
        text=replace(text,hook,"                if screen!='NONE' or 'end' not in commands or not (root/'finish').exists():continue")
        text=replace(text,"cmd='play 1 0'","cmd='end'")
    else:
        text=replace(text,hook,"                if screen!='NONE' or 'play' not in commands or 'Dagger Spray' not in hand or not (root/'finish').exists():continue")
        text=replace(text,"cmd='play 1 0'","cmd='play '+str(hand.index('Dagger Spray')+1)")
    return text

def run(i,branch):
    src=HERE/f'INPUT_{i}.json';d=files.read(src);guardian=i==8274
    choices=['ordinary','card','take0','leave'] if branch=='pick' else ['card','back','leave']
    cfg=dict(d['pre'],seed=str(d['job']['seed']),actors=d['actors']['rows'],choices=choices)
    def setup(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(root)]
    with TemporaryDirectory() as temp:
        td=Path(temp);code=td/'ReturnedPurse.java';code.write_text(java(guardian));peer=td/'peer.py';peer.write_text(controller(guardian))
        compile(peer.read_text(),'original boss controller','exec')
        out=native.run(d['job']['seed'],f'philo-boss-{i}-{branch}',[code],peer,setup)
        out.update(input=files.sha(src),fixture=files.sha(code),peer=files.sha(peer))
    files.write(HERE/f'ORIGINAL_{i}_{branch}.json',out);print(i,branch,out['event'],out['rows'][0]['rewards'],out['rows'][-1]['screen'],flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[2:]):run(i,sys.argv[1])
