"""Replay the natural Golden Wing opening through original choices, then use its result-page inventory."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys
from ..registered_louse_dagger_turn import native
HERE=Path(__file__).resolve().parent
files=native.previous.campaign.files
ACTIONS={'leave':'choose 0','brew':'potion use 1','first':'potion discard 0','second':'potion discard 1'}

def run(branch):
    path=native.archive(25)/'ACTIONS.jsonl';journal=[json.loads(l) for l in path.read_bytes().splitlines()]
    prefix=journal[:232];assert prefix[-1]['command']=='choose 1'
    original=prefix[-1]['after']['raw']['game_state']
    assert original['screen_state']['event_id']=='Golden Wing' and original['choice_list']==['leave']
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=prefix,branch=branch,command=ACTIONS[branch],display=display,card=0)))
        return []
    code=Path(native.branch_peer.__file__).read_text()
    start=code.index('            if before is None:');end=code.index("    save('timed_out')",start)
    code=code[:start]+(HERE/'peer.inc').read_text()+'\n'+code[end:]
    code=code.replace('pos=0;started=False','pos=0;rows=[];started=False').replace('last=last,rows=[]','last=last,rows=rows')
    with TemporaryDirectory() as tmp:
        peer=Path(tmp)/'peer.py';peer.write_text(code)
        out=native.previous.live.run(original['seed'],'random25-golden-wing-'+branch,[],peer,setup)
        out.update(driver=files.sha(peer),journal=files.sha(path),branch=branch)
    if out['status']!='settled':
        files.write(HERE/f'STOP_{branch}.json',out);raise ValueError((out['status'],out['prefix'],out.get('last')))
    out.pop('before',None);out.pop('after',None);out.pop('last',None)
    files.write(HERE/f'ORIGINAL_{branch}.json',out);print(branch,[(r['screen'],r['belt']) for r in out['rows']],flush=True)
if __name__=='__main__':
    for b in sys.argv[1:]:run(b)
