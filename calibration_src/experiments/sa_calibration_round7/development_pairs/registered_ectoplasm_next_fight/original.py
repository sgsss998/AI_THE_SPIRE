"""The real Chosen is defeated by Predator+ and generates ordinary second-act rewards under Ectoplasm."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_elite_generation import original as base
from .source import HERE,files

def java():
    t=base.java_text()
    t=base.replace(t,'phase=1;AbstractDungeon.floorNum=','''phase=1;AbstractDungeon.actNum=2;
            field(AbstractDungeon.class,"cardUpgradedChance").setFloat(null,0.125f);AbstractDungeon.floorNum=''')
    t=t.replace('AbstractDungeon.eliteMonsterList','AbstractDungeon.monsterList')
    t=base.replace(t,'new MonsterRoomElite()','new MonsterRoom()')
    t=base.replace(t,'(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+c.get(0).getAsString()).newInstance()','RelicLibrary.getRelic(c.get(0).getAsString()).makeCopy()')
    t=base.replace(t,'setCounter(c.get(1).getAsInt()-1)','setCounter(c.get(1).getAsInt())')
    t=base.replace(t,'m.currentHealth=1;m.currentBlock=0;', '''m.currentHealth=10;m.currentBlock=0;m.powers.clear();
                m.addPower(new com.megacrit.cardcrawl.powers.PoisonPower(m,p,10));
                m.addPower(new com.megacrit.cardcrawl.powers.CorpseExplosionPower(m));
                m.addPower(new com.megacrit.cardcrawl.powers.StrengthPower(m,4));
                p.powers.clear();p.addPower(new com.megacrit.cardcrawl.powers.WeakPower(p,3,false));
                p.addPower(new com.megacrit.cardcrawl.powers.HexPower(p,1));p.currentBlock=0;
                com.megacrit.cardcrawl.ui.panels.EnergyPanel.totalCount=6;''')
    return base.replace(t,'CardLibrary.getCopy("Dagger Spray")','CardLibrary.getCopy("Predator",1,0)')

def run(branch):
    inp=HERE/'INPUT_5965.json';data=files.read(inp);v=data['before'];assert v['last']['card']=='Predator' and v['last']['rank']==1
    choices=(['ordinary','card','bowl'] if branch=='bowl' else ['card','back','ordinary','card','take1'])
    cfg=dict(v,seed=str(data['job']['seed']),burning=False,encounter='Chosen',monster='Chosen',enemy_count=1,choices=choices)
    cfg['belt']=[None if s=='Potion Slot' else s for s in v['belt']]
    def setup(out,display):
        (out/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(out)]
    controller=base.replace(base.peer_text(),"hand!=['Dagger Spray']","hand!=['Predator']")
    controller=base.replace(controller,"cmd='play 1'","cmd='play 1 0'")
    with TemporaryDirectory() as temp:
        root=Path(temp);j=root/'ReturnedPurse.java';p=root/'peer.py';j.write_text(java());p.write_text(controller)
        record=base.native.run(data['job']['seed'],'chosen-ecto-next-'+branch,[j],p,setup)
        record.update(input=files.sha(inp),fixture=files.sha(j),controller=files.sha(p))
    files.write(HERE/f'ORIGINAL_5965_{branch}.json',record)
    print(branch,record['event'],record['rows'][0]['rewards'],flush=True)
if __name__=='__main__':
    for branch in sys.argv[1:]:run(branch)
