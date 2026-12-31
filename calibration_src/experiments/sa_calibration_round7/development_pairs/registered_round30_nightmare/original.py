"""Replay the ten actual opening inputs, then select each physical card in Nightmare's hand."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json,sys
from ..registered_louse_dagger_turn import native
HERE=Path(__file__).resolve().parent
BRANCHES={'first_defend':(0,), 'second_defend':(1,), 'first_strike':(2,), 'second_strike':(3,),
          'replace_strike_one':(0,1),'replace_strike_two':(0,2),'undo':(0,'undo',3)}
def run(name):
    journal=native.archive(30)/'ACTIONS.jsonl'
    history=[json.loads(l) for l in journal.read_bytes().splitlines()][:10]
    assert history[-1]['command']=='play 2'
    code=Path(native.branch_peer.__file__).read_text()
    code=code.replace('def save(status,after=None):','steps=[]; pending=None\n    def save(status,after=None):').replace('last=last,rows=[]','last=last,rows=steps')
    start=code.index('            if before is None:')
    end=code.index("    save('timed_out')",start)
    code=code[:start]+(HERE/'peer.inc').read_text()+'\n'+code[end:]
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=history,card=0,ops=BRANCHES[name],display=display)))
        return []
    with TemporaryDirectory() as folder:
        peer=Path(folder)/'peer.py';peer.write_text(code)
        doc=native.previous.live.run(history[0]['before']['raw']['game_state']['seed'],'random30-nightmare-'+name,[],peer,prepare)
        doc.update(journal=native.previous.campaign.files.sha(journal),driver=native.previous.campaign.files.sha(peer),branch=name)
    target=HERE/(('' if doc.get('status')=='settled' else 'ATTEMPT_')+'ORIGINAL_'+name+'.json.gz')
    target.write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
    print(name,doc['status'],doc.get('prefix'),len(doc.get('rows',[])),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,sys.argv[1:] or BRANCHES))
