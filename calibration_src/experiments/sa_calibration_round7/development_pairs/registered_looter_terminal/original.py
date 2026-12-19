"""Replay 131 actual original decisions, then vary only the player's HP before End Turn."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json
from ..event_deck_selection import live
from ..registered_family_candidate import campaign
HERE=Path(__file__).resolve().parent

def run(delta):
    root=campaign.files.HERE/'background_native/development/random13/recording'
    path=root/'ACTIONS.jsonl';q=campaign.files.read(root/'RESULT.json')
    assert q['trace_sha256']==campaign.files.sha(path)
    rows=[json.loads(r) for r in path.read_bytes().splitlines()]
    assert len(rows)==132 and rows[-1]['command']=='end'
    src=HERE.parent/'registered_fungi_wait/peer.py'
    signature=src.read_text().split('def signature(raw):',1)[1].split('\ndef run(root):',1)[0]
    def prepare(folder,display):
        (folder/'plan').write_text(json.dumps(dict(rows=rows[:-1],target=rows[-1]['before']['raw'],display=display,delta=delta)))
        return ['-Dr7.looterRoot='+str(folder),'-Dr7.looterControl='+str(delta)]
    with TemporaryDirectory() as t:
        d=Path(t);peer=d/'peer.py'
        peer.write_text((HERE/'peer.py').read_text().replace('# SHARED_SIGNATURE','def signature(raw):'+signature))
        java=d/'Intent.java';java.write_bytes((HERE/'Intent.java').read_bytes())
        result=live.run(q['seed'],f'random13-looter-{delta}',[java],peer,prepare)
        result.update(journal=campaign.files.sha(path),peer=campaign.files.sha(peer))
    out=HERE/f'RETAIL_plus{delta}.json.gz'
    out.write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0));print(delta,len(result['phases']),flush=True)

if __name__=='__main__':
    import sys
    for delta in map(int,sys.argv[1:]):run(delta)
