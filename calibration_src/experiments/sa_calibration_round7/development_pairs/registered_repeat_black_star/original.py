"""Play an original elite battle, read each generated item and take both physical relics in either order."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_burning_bottle import original as witness
from ..registered_elite_generation import original as baseline
from .source import HERE,files

def run(index,branch):
    path=HERE/f'INPUT_{index}.json';d=files.read(path)
    name,monster=baseline.ENCOUNTERS[d['enemies'][0]]
    choices=['relic:'+k for k in (d['drops'] if branch=='forward' else reversed(d['drops']))]
    if d['burning']:choices.insert(0 if branch=='reverse' else len(choices),'green')
    if any(r['kind']=='POTION' for r in d['physical']):choices.append('potion')
    choices.extend(['ordinary','card','take0' if branch=='forward' else 'take2'])
    cfg=dict(d['before'],seed=str(d['job']['seed']),streams=d['streams'],pools=d['pools'],burning=d['burning'],
        encounter=name,monster=monster,enemy_count=len(d['enemies']),choices=choices)
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(root)]
    with TemporaryDirectory() as temp:
        folder=Path(temp);java=folder/'ReturnedPurse.java';peer=folder/'peer.py'
        code=baseline.replace(witness.java(),'(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+c.get(0).getAsString()).newInstance()',
            'RelicLibrary.getRelic(c.get(0).getAsString()).makeCopy()')
        java.write_text(baseline.replace(code,'setCounter(c.get(1).getAsInt()-1)','setCounter(c.get(1).getAsInt())'))
        peer.write_text(baseline.replace(witness.peer(),'frame.update(physical)','frame.update(physical);frame["actual_green_key"]=frame["keys"][1]'))
        r=baseline.native.run(d['job']['seed'],f'repeat-black-star-{index}-{branch}',[java],peer,prepare)
        r.update(input=files.sha(path),fixture=files.sha(java),controller=files.sha(peer),branch=branch)
    files.write(HERE/f'ORIGINAL_{index}_{branch}.json',r)
    print(index,branch,r['status'],len(r['rows']),flush=True)

if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        for b in ('forward','reverse'):run(i,b)
