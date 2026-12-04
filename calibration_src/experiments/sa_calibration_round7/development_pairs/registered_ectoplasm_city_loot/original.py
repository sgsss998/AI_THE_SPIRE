"""Recreate the physical pre-hit state and let the original Shelled Parasite battle pay its rewards."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_ectoplasm_next_fight import original as prior
from .source import HERE

def java():
    text = prior.java()
    start = text.index('m.currentHealth=10;m.currentBlock=0;')
    stop = text.index('EnergyPanel.totalCount=6;', start) + len('EnergyPanel.totalCount=6;')
    return text[:start] + '''m.currentHealth=14;m.currentBlock=0;m.powers.clear();
                m.addPower(new com.megacrit.cardcrawl.powers.PlatedArmorPower(m,3));
                m.addPower(new com.megacrit.cardcrawl.powers.PoisonPower(m,p,5));
                m.addPower(new com.megacrit.cardcrawl.powers.WeakPower(m,1,false));
                m.addPower(new com.megacrit.cardcrawl.powers.StrengthPower(m,1));
                p.powers.clear();p.currentBlock=0;
                p.addPower(new com.megacrit.cardcrawl.powers.EnergizedPower(p,1));
                com.megacrit.cardcrawl.ui.panels.EnergyPanel.totalCount=5;''' + text[stop:]

def run(branch):
    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory
    path=HERE/'INPUT_5965.json'
    data=prior.files.read(path)
    v=data['before']
    assert v['last']['card']=='Predator' and v['last']['rank']==1 and v['stats'][:4]==[28,66,0,20]
    assert v['last']['battle'][954-898]==1 and v['actors'][0]['hp']==14
    choices={'card':['card','back','ordinary','card','take1'], 'bowl':['ordinary','card','bowl']}[branch]
    cfg=dict(v,seed=str(data['job']['seed']),burning=False,encounter='Shell Parasite',
             monster='Shelled Parasite',enemy_count=1,choices=choices,
             belt=[None if s=='Potion Slot' else s for s in v['belt']])
    def setup(out,display):
        (out/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(out)]
    controller=prior.base.replace(prior.base.peer_text(),"hand!=['Dagger Spray']","hand!=['Predator']")
    controller=prior.base.replace(controller,"cmd='play 1'","cmd='play 1 0'")
    with TemporaryDirectory() as temp:
        root=Path(temp); src=root/'ReturnedPurse.java'; peer=root/'peer.py'
        src.write_text(java()); peer.write_text(controller)
        out=prior.base.native.run(data['job']['seed'],'shelled-ecto-bowl-'+branch,[src],peer,setup)
        out.update(input=prior.files.sha(path),fixture=prior.files.sha(src),controller=prior.files.sha(peer))
    prior.files.write(HERE/f'ORIGINAL_5965_{branch}.json',out)
    print(branch,out['event'],out['rows'][0]['rewards'],flush=True)
if __name__=='__main__':
    import sys
    for branch in sys.argv[1:]:run(branch)
