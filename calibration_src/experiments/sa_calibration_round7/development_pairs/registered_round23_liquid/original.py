"""Replay the same blank-seed game, then click each actual discard-pile object independently."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
from ..registered_louse_dagger_turn import native

HERE=Path(__file__).resolve().parent
def run(index):
    file=HERE/f'ORIGINAL_{index:02d}.json.gz'
    if file.is_file() and json.loads(gzip.decompress(file.read_bytes()))['status']=='settled':
        return
    journal=native.archive(23)/'ACTIONS.jsonl'
    history=[json.loads(l) for l in journal.read_bytes().splitlines()][:117]
    assert history[-1]['command']=='potion use 0' and history[-1]['before']['raw']['game_state']['potions'][0]['id']=='LiquidMemories'
    code=Path(native.branch_peer.__file__).read_text()
    start=code.index('            if before is None:')
    end=code.index("    save('timed_out')",start)
    code=code[:start]+(HERE/'return_peer.inc').read_text().rstrip()+'\n'+code[end:]
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=history,card=index,display=display)))
        return []
    with TemporaryDirectory() as folder:
        peer=Path(folder)/'peer.py';peer.write_text(code)
        doc=native.previous.live.run(history[0]['before']['raw']['game_state']['seed'],f'random23-discard-{index}',[],peer,prepare)
        doc.update(journal=native.previous.campaign.files.sha(journal),driver=native.previous.campaign.files.sha(peer),index=index)
    dest=file if doc.get('status')=='settled' else file.with_name('ATTEMPT_'+file.name)
    dest.write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
    print(index,doc.get('status'),doc.get('prefix'),flush=True)
if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--indices',nargs='+',type=int,default=[6,1,2,4,7,0,3,5,8,9,10])
    cli.add_argument('--workers',type=int,default=2)
    opt=cli.parse_args()
    with ThreadPoolExecutor(opt.workers) as pool:list(pool.map(run,opt.indices))
