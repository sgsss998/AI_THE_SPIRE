"""Run original end-turn, poison death and generated Snake Plant rewards, then take both alternatives."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_ectoplasm_next_fight import original as prior
from .source import HERE,files

def java():
    text=prior.java()
    start=text.index('m.currentHealth=10;m.currentBlock=0;')
    stop=text.index('EnergyPanel.totalCount=6;',start)+len('EnergyPanel.totalCount=6;')
    text=text[:start]+'''m.currentHealth=10;m.currentBlock=4;m.powers.clear();
                m.addPower(new com.megacrit.cardcrawl.powers.CorpseExplosionPower(m));
                m.addPower(new com.megacrit.cardcrawl.powers.PoisonPower(m,p,11));
                m.addPower(new com.megacrit.cardcrawl.powers.WeakPower(m,1,false));
                m.addPower(new com.megacrit.cardcrawl.powers.MalleablePower(m,5));
                m.addPower(new com.megacrit.cardcrawl.powers.StrengthPower(m,1));
                p.currentBlock=10;p.powers.clear();
                com.megacrit.cardcrawl.ui.panels.EnergyPanel.totalCount=0;'''+text[stop:]
    return prior.base.replace(text,'p.hand.group.add(CardLibrary.getCopy("Predator",1,0));','''for(JsonElement v:plan.getAsJsonObject("last").getAsJsonArray("hand")){
                JsonArray c=v.getAsJsonArray();p.hand.group.add(CardLibrary.getCopy(c.get(0).getAsString(),c.get(1).getAsInt(),0));
            }''')

def run(branch):
    path=HERE/'INPUT_5965.json'; data=files.read(path); v=data['before']
    assert v['last']['action']==170 and v['last']['hand'] and v['stats'][:4]==[21,66,0,22]
    choices={'card':['card','back','ordinary','card','take1'],'bowl':['ordinary','card','bowl']}[branch]
    cfg=dict(v,seed=str(data['job']['seed']),burning=False,encounter='Snake Plant',monster='SnakePlant',enemy_count=1,
             choices=choices,belt=[None if s=='Potion Slot' else s for s in v['belt']])
    def prepare(out,display):
        (out/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(out)]
    ctl=prior.base.peer_text()
    ctl=prior.base.replace(ctl,"'play' not in commands or hand!=['Dagger Spray']","'end' not in commands or hand!=[r[0] for r in cfg['last']['hand']]")
    ctl=prior.base.replace(ctl,"cmd='play 1'","cmd='end'")
    with TemporaryDirectory() as tmp:
        root=Path(tmp);j=root/'ReturnedPurse.java';p=root/'peer.py';j.write_text(java());p.write_text(ctl)
        record=prior.base.native.run(data['job']['seed'],'snake-ecto-poison-'+branch,[j],p,prepare)
        record.update(input=files.sha(path),fixture=files.sha(j),controller=files.sha(p))
    files.write(HERE/f'ORIGINAL_5965_{branch}.json',record)
    print(branch,record['event'],record['rows'][0]['rewards'],flush=True)
if __name__=='__main__':
    for branch in sys.argv[1:]:run(branch)
