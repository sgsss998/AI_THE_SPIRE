"""Test the independently encountered weak green louse on floor one, from this original game's own Neow."""
import json,gzip,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_round23_corpse_clock import original as prior
HERE=Path(__file__).resolve().parent
def run(mode):
    journal=prior.native.archive(27)/'ACTIONS.jsonl';all_rows=[json.loads(x) for x in journal.read_bytes().splitlines()];rows=all_rows[:15]
    assert len(all_rows)==236 and rows[12]['command']=='play 2 0' and rows[12]['before']['raw']['game_state']['combat_state']['hand'][1]['id']=='Strike_G'
    trace=prior.observer().replace('(AbstractDungeon.floorNum!=5 && AbstractDungeon.floorNum!=7)','AbstractDungeon.floorNum!=1')
    sig=Path(prior.native.branch_peer.__file__).read_text();sig=sig[sig.index('def faces(cards):'):sig.index('def run(root):')]
    code=(prior.HERE/'peer.py').read_text();start=code.index('            window=');end=code.index('            if window:',start)
    code=(code[:start]+"            window='green' if 12<=pos<=15 else ''\n"+code[end:]).replace('pos in (92,113)','pos==13').replace('# SHARED_SIGNATURE',sig)
    if mode=='other':
        marker="            target=seq[pos]['before']['raw'] if pos<len(seq) else seq[-1]['after']['raw']"
        assert code.count(marker)==1
        code=code.replace(marker,'''            if pos==13:
                g=q['game_state'];cb=g.get('combat_state') or {};ms=cb.get('monsters') or []
                if len(ms)!=2 or g['floor']!=1 or g['screen_type']!='NONE' or [m['current_hp'] for m in ms]!=[4,9] or ms[1]['block']!=11:continue
                updates=frames()
                if not updates:continue
                record('control_after',q,updates[-1]['frame']);return save('settled')
'''+marker)
        code=code.replace("cmd=seq[pos]['command'];pos+=1","cmd='play 2 1' if pos==12 else seq[pos]['command'];pos+=1")
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(rows=rows,display=display,mode=mode)));return ['-Dr7.fungihold='+str(root)]
    with TemporaryDirectory() as t:
        folder=Path(t);java=folder/'Observe.java';java.write_text(trace);peer=folder/'peer.py';peer.write_text(code)
        d=prior.live.run(rows[0]['before']['raw']['game_state']['seed'],'louse27-'+mode,[java],peer,prepare)
        d.update(journal=prior.files.sha(journal),observer=prior.files.sha(java),peer=prior.files.sha(peer))
    (HERE/f'ORIGINAL_{mode}.json.gz').write_bytes(gzip.compress(json.dumps(d).encode(),mtime=0));print(mode,d['status'],d['prefix'],len(d['updates']),flush=True)
if __name__=='__main__':
    for mode in sys.argv[1:] or ['immediate','split']:run(mode)
