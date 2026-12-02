"""Replay original game 14 and compare the Guardian's attack at lethal and surviving HP."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
import sys
from . import long_replay as live
from ..registered_family_candidate import campaign
from ..registered_looter_terminal import original as thief

HERE=Path(__file__).resolve().parent
ROOT=campaign.files.HERE/'background_native/development/random14/recording'
def run(delta):
    src=ROOT/'ACTIONS.jsonl';rows=[json.loads(x) for x in src.read_bytes().splitlines()]
    assert len(rows)==307 and rows[-1]['command']=='end' and not campaign.files.read(ROOT/'AUTOSAVE_SEED.json')['seed_set']
    src_peer=HERE.parent/'registered_fungi_wait/peer.py'
    signature=src_peer.read_text().split('def signature(raw):',1)[1].split('\ndef run(root):',1)[0]
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(rows=rows[:-1],target=rows[-1]['before']['raw'],delta=delta,display=display)))
        return ['-Dr7.guardianEnd='+str(root),'-Dr7.guardianExtraHp='+str(delta)]
    native=(thief.HERE/'peer.py').read_text().replace("g['current_hp']!=1+cfg['delta']","g['current_hp']!=3+cfg['delta']").replace("c.get('turn',0)>2","c.get('turn',0)>9")
    native=native.replace("i+=1;deadline=time.monotonic()+90","i+=1;deadline=time.monotonic()+150\n                if i%20==0:write('running')")
    with TemporaryDirectory() as t:
        root=Path(t);peer=root/'peer.py';peer.write_text(native.replace('# SHARED_SIGNATURE','def signature(raw):'+signature))
        jf=root/'Guardian.java';jf.write_bytes((HERE/'Guardian.java').read_bytes())
        seed=campaign.files.read(ROOT/'RESULT.json')['seed']
        doc=live.run(seed,f'random14-guardian-{delta}',[jf],peer,prepare)
        doc.update(journal=campaign.files.sha(src),peer=campaign.files.sha(peer))
    dest=HERE/f'RETAIL_plus{delta}.json.gz';dest.write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
    print(delta,len(doc['phases']),doc['phases'][-1],flush=True)

if __name__=='__main__':
    for delta in map(int,sys.argv[1:]):run(delta)
