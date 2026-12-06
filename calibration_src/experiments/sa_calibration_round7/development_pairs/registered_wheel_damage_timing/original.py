"""Return to the original random run, discard Liquid Memories on a chosen wheel stage and settle its injury."""
import gzip,json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_louse_dagger_turn import native
HERE=Path(__file__).resolve().parent
files=native.previous.campaign.files

def run(branch):
    journal=native.archive(23)/'ACTIONS.jsonl';original=[json.loads(line) for line in journal.read_bytes().splitlines()]
    history=original[:45]
    assert history[-1]['after']['raw']['game_state']['choice_list']==['play']
    held=True;plan=[]
    for page,choice,hp in [('EVENT','play',40),('EVENT','spin',40),('EVENT','prize?',40),('EVENT','leave',31)]:
        if branch==choice:
            plan.append([page,choice,hp,True,'potion discard 0'])
            held=False
        plan.append([page,choice,hp,held,'choose 0'])
    plan.append(['MAP','x=5',31,held,None])
    def setup(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=history,card=0,display=display,steps=plan)))
        return ['-Dr7.wheeltrace='+str(root/'wheel')] if branch=='rng' else []
    code=Path(native.branch_peer.__file__).read_text()
    start=code.index('            if before is None:')
    end=code.index("    save('timed_out')",start)
    code=code[:start]+(HERE/'peer.inc').read_text()+'\n'+code[end:]
    code=code.replace('pos=0;started=False','pos=0;stages=[];started=False').replace('last=last,rows=[]','last=last,rows=stages')
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/'peer.py';p.write_text(code)
        witness=[HERE.parent/'registered_wheel_removal'/'WheelTrace.java'] if branch=='rng' else []
        out=native.previous.live.run(history[0]['before']['raw']['game_state']['seed'],'random23-wheel-'+branch,witness,p,setup)
        out.update(journal=files.sha(journal),driver=files.sha(p),branch=branch)
    assert out['status']=='settled' and out['prefix']==45 and len(out['rows'])==len(plan), (out['status'],out['last'])
    out.pop('before',None);out.pop('after',None);out.pop('last',None)
    dest=HERE/('ORIGINAL_'+branch.replace('?','')+'.json')
    files.write(dest,out);print(branch,[(f['choice'],f['hp'],f['belt'][0][0]) for f in out['rows']],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:]:run(name)
