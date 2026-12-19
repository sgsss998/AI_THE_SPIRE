from tempfile import TemporaryDirectory
from pathlib import Path
import sys,json,gzip
from ..registered_louse_dagger_turn.native import previous,branch_peer,archive
HERE=Path(__file__).resolve().parent
def run(mode):
    assert mode in ('draw','spores','remove_spores')
    folder=archive(20);file=folder/'ACTIONS.jsonl';rows=[json.loads(l) for l in file.read_bytes().splitlines()][:24 if mode=='draw' else 126]
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=rows,mode=mode,display=display)))
        return ['-Dr7.roundPower='+str(root),'-Dr7.roundMode='+mode]
    with TemporaryDirectory() as temp:
        p=Path(temp)/'peer.py';src=Path(branch_peer.__file__).read_text().split('def faces(cards):',1)[1].split('\ndef run(root):',1)[0]
        p.write_text((HERE/'power_peer.py').read_text().replace('# SHARED_SIGNATURE','def faces(cards):'+src))
        result=previous.live.run(rows[0]['before']['raw']['game_state']['seed'],'random20-'+mode,[HERE/'RoundPower.java'],p,setup)
        result.update(journal=previous.campaign.files.sha(file),driver=previous.campaign.files.sha(p))
    (HERE/f'RETAIL_{mode}.json.gz').write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0))
    print(mode,result['status'],len(result['phases']),flush=True)
if __name__=='__main__':
    for m in sys.argv[1:]:run(m)
