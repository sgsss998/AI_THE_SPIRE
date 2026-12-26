"""Cause a real Guardian victory and click the displayed gold purse and each mutually exclusive card outcome."""
import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_bowl_following import retail
from .source import HERE,files

def run(branch):
    path=HERE/'INPUT_5965.json';d=files.read(path)
    choices=['ordinary','card','back','card','bowl' if branch=='bowl' else 'take2','leave']
    cfg=dict(d['before'],seed=str(d['job']['seed']),streams=d['streams'],choices=choices)
    def setup(folder,display):
        (folder/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dr7.bowlpurse='+str(folder)]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);code=folder/'ReturnedPurse.java';peer=folder/'peer.py'
        java=retail.replace(retail.java_text(True),'(AbstractRelic)Class.forName("com.megacrit.cardcrawl.relics."+c.get(0).getAsString()).newInstance()','RelicLibrary.getRelic(c.get(0).getAsString()).makeCopy()')
        java=retail.replace(java,'setCounter(c.get(1).getAsInt()-1)','setCounter(c.get(1).getAsInt())')
        code.write_text(java);peer.write_text(retail.peer_text(True))
        out=retail.template.run(d['job']['seed'],'guardian-ectoplasm-'+branch,[code],peer,setup)
        out.update(input=files.sha(path),fixture=files.sha(code),controller=files.sha(peer))
    files.write(HERE/f'ORIGINAL_5965_{branch}.json',out)
    print(branch,out['status'],len(out['rows']),flush=True)
if __name__=='__main__':
    for p in sys.argv[1:]:run(p)
