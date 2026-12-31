"""Trace the split offspring's hit and the independent poison death before control returns."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json,sys
from ..registered_round23_corpse_clock import original as base
HERE=Path(__file__).resolve().parent

def run(mode):
    journal=base.native.archive(27)/'ACTIONS.jsonl'
    all_rows=[json.loads(b) for b in journal.read_bytes().splitlines()]
    rows=all_rows[:197]
    assert [rows[i-1]['command'] for i in (142,143,144,194,195,196)]==['play 1 0','play 2 2','end','play 3','end','play 2 3']
    observe=base.observer().replace('AbstractDungeon.floorNum!=5 && AbstractDungeon.floorNum!=7','AbstractDungeon.floorNum!=8 && AbstractDungeon.floorNum!=11')
    peer=(base.HERE/'peer.py').read_text()
    a=peer.index('            window=');b=peer.index('            if window:',a)
    peer=peer[:a]+"            window='medium' if 140<=pos<=144 else 'small' if 192<=pos<=197 else ''\n"+peer[b:]
    peer=peer.replace('pos in (92,113)','pos in (142,195)')
    signature=Path(base.native.branch_peer.__file__).read_text()
    peer=peer.replace('# SHARED_SIGNATURE',signature[signature.index('def faces(cards):'):signature.index('def run(root):')])
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(rows=rows,mode=mode,display=display)));return ['-Dr7.fungihold='+str(root)]
    with TemporaryDirectory() as temp:
        t=Path(temp);java=t/'Observe.java';java.write_text(observe);driver=t/'peer.py';driver.write_text(peer)
        result=base.live.run(all_rows[0]['before']['raw']['game_state']['seed'],'slime27-'+mode,[java],driver,prepare)
        result.update(original_journal=base.files.sha(journal),observer=base.files.sha(java),driver=base.files.sha(driver))
    (HERE/f'ORIGINAL_{mode}.json.gz').write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0))
    print(mode,result['status'],result['prefix'],len(result['updates']),list(result['states']),flush=True)
if __name__=='__main__':
    for mode in sys.argv[1:] or ('immediate','split'):run(mode)
