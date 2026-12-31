"""Win the original Nob fight with the registered sixth card, then exercise both Bowl alternatives."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_bowl_elite_loot import original as previous
from .source import HERE,files

def run(branch):
    path=HERE/'INPUT_4925.json';data=files.read(path)
    choices=['relic:Lizard Tail','potion','ordinary','card','bowl' if branch=='bowl' else 'take1']
    cfg=dict(data['before'],seed=str(data['job']['seed']),streams=data['streams'],pools=data['pools'],
             burning=data['burning'],encounter='Gremlin Nob',monster='GremlinNob',enemy_count=1,choices=choices)
    def setup(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(root)]
    rep=previous.baseline.replace
    code=rep(previous.witness.java(),'(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+c.get(0).getAsString()).newInstance()',
             'RelicLibrary.getRelic(c.get(0).getAsString()).makeCopy()')
    code=rep(code,'setCounter(c.get(1).getAsInt()-1)','setCounter(c.get(1).getAsInt())')
    code=rep(code,'m.currentHealth=1;m.currentBlock=0;', '''m.currentHealth=2;m.currentBlock=0;
                m.powers.clear();
                m.addPower(new com.megacrit.cardcrawl.powers.WeakPower(m,4,false));
                m.addPower(new com.megacrit.cardcrawl.powers.StrengthPower(m,30));
                m.addPower(new com.megacrit.cardcrawl.powers.AngerPower(m,3));
                p.powers.clear();p.addPower(new com.megacrit.cardcrawl.powers.VulnerablePower(p,2,false));
                p.currentBlock=10;com.megacrit.cardcrawl.ui.panels.EnergyPanel.totalCount=1;
                if(p.getRelic("Velvet Choker").counter!=5)throw new IllegalStateException("Different prior card count");''')
    code=rep(code,'CardLibrary.getCopy("Dagger Spray")','CardLibrary.getCopy("Strike_G")')
    peer=rep(previous.witness.peer(),"hand!=['Dagger Spray']","hand!=['Strike_G']")
    peer=rep(peer,"cmd='play 1'","cmd='play 1 0'")
    peer=rep(peer,'frame.update(physical)','frame.update(physical);frame["actual_green_key"]=frame["keys"][1]')
    with TemporaryDirectory() as tmp:
        root=Path(tmp);j=root/'ReturnedPurse.java';p=root/'peer.py';j.write_text(code);p.write_text(peer)
        r=previous.baseline.native.run(data['job']['seed'],'cauldron-nob-sixth-'+branch,[j],p,setup)
        r.update(input=files.sha(path),fixture=files.sha(j),controller=files.sha(p),branch=branch)
    files.write(HERE/f'ORIGINAL_4925_{branch}.json',r)
    print(branch,r['status'],r['event'],r['rows'][0]['relics'],flush=True)

if __name__=='__main__':
    for branch in sys.argv[1:]:run(branch)
