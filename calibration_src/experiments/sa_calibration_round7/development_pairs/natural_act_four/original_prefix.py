"""Start an unmodified A20 Silent with only the game seed, no fixture, replay, or deck import."""
import json,sys
from importlib import import_module
from . import arena,battle
from . import normal_client as live
from ...background_native.verify_fresh_offline import config
from experiments.sa_calibration_round3.fresh.replay import model

def run(file,cap,tag='v1'):
    data=json.loads((arena.HERE/file).read_bytes());seed=data['seed'];actions=data['actions'][:cap]
    source_edition=data.get('edition',arena.edition.__name__);ed=import_module(source_edition)
    e=ed.make_engine();s=ed.make_session(e);f=s.reset(seed,ascension=20,final_act=True);plan=[]
    for a in actions:
        state=model(f,e)
        # Real CommunicationMod uses choose-list indexes on maps. Sparse x coordinates
        # live in rows; keep their ordered list for independent matching.
        state['action']=a;plan.append(state);f=arena.natural.step(s,f,a)
    plan.append(model(f,e))
    peer=arena.HERE/'original_peer.py'
    journal=arena.HERE/f'original-inputs-{seed}-{tag}.jsonl'
    if journal.exists():raise FileExistsError('Preserve prior original evidence '+str(journal))
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(seed=seed,display=display,plan=plan,journal=str(journal),transport=config()['snapshot'])))
        return []
    out=live.run(seed,'neow-fresh-'+str(seed),[],peer,prepare)
    out.update(kind='fresh original from Neow; only A20, character, unsigned seed supplied',file=file,requested_inputs=len(actions))
    arena.write(arena.HERE/f'ORIGINAL_OPEN_{seed}_{tag}.json',out)
    print(out['inputs'],out['finish'],out.get('first_difference'),flush=True)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),sys.argv[3] if len(sys.argv)>3 else 'v1')
