"""Repeat the original run from Neow and exercise the mushroom confirmation's potion slot."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json,sys
from ..registered_louse_dagger_turn import native as old
HERE=Path(__file__).resolve().parent

def run(choice):
    assert choice in ('use','discard')
    journal=old.archive(20)/'ACTIONS.jsonl'
    rows=[json.loads(z) for z in journal.read_text().splitlines()][:97]
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=rows,choice=choice,display=display,target=0)))
        return ['-Dr7.fruitTrace='+str(root)]
    with TemporaryDirectory() as tmp:
        peer=Path(tmp)/'peer.py'
        signature=Path(old.branch_peer.__file__).read_text().split('def faces(cards):',1)[1].split('\ndef run(root):',1)[0]
        shared=(old.HERE/'louse_peer.py').read_text().replace('# SHARED_SIGNATURE','def faces(cards):'+signature)
        shared=shared.split("            g=q['game_state'];screen=g['screen_type'];s=g['screen_state']",1)[0]
        peer.write_text(shared+(HERE/'fruit_peer_tail.txt').read_text())
        result=old.previous.live.run(rows[-1]['before']['raw']['game_state']['seed'],'ambush-fruit-'+choice,[HERE/'FruitTrace.java'],peer,prepare)
        result.update(choice=choice,journal=old.previous.campaign.files.sha(journal),peer_sha=old.previous.campaign.files.sha(peer))
    (HERE/f'ORIGINAL_{choice}.json.gz').write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0))
    print(choice,result['status'],len(result['states']),len(result['phases']),flush=True)

if __name__=='__main__':
    for choice in sys.argv[1:]:run(choice)
