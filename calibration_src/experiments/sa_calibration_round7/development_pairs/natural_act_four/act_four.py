"""Re-enter from Neow, sign every public action in the route, then play the remaining decisions."""
import json
from hashlib import sha256
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.sa_calibration_round3.fresh.replay import model
from . import arena,cultist_blast,early_upgrades
from ...deep_state.natural import run as natural

def verify(file,output):
    source=json.loads((arena.HERE/file).read_bytes())
    ed=cultist_blast;e=ed.make_engine();s=ed.make_session(e);f=s.reset(source['seed'],ascension=20,final_act=True)
    h=sha256();milestones=[];prior=None
    for i,a in enumerate([*source['actions'],None]):
        physical=(int(f.state.vector[3]),tuple(f.state.vector[12:15]))
        if physical!=prior or a is None:
            current=model(f,e)
            milestones.append(dict(index=i,page=f.page,stats=current['resources'],keys=current['keys'],enemies=current.get('enemies',[]),
                                   legal=current['supported'],done=current['done'],won=current['won']))
            prior=physical
        if a is not None:
            if not f.supported_actions[a]:raise ValueError((i,a,model(f,e)))
            h.update(natural.fingerprint(f));f=natural.step(s,f,a)
    record=dict(seed=source['seed'],ascension=20,character='THE_SILENT',final_act=True,
         signed_edition=ed.__name__,signature=ed.interface_signature().metadata(),method='ordinary reset plus the listed public actions, with no save or resource injection; targeted seed and tactical branch selection',
         actions=source['actions'],source=file,action_frames_sha256=h.hexdigest(),milestones=milestones,ending=model(f,e))
    arena.write(arena.HERE/output,record)
    return record
def play():
    signed=verify('ACT4_FIRST_PUBLIC.json','ACT4_VERIFIED.json')
    assert signed['ending']['resources'][3:]==[52,4,20] and signed['ending']['keys']==[True,True,True]
    plan=SimpleNamespace(Search=arena.conserve.Search,chooser=early_upgrades.chooser)
    bind(arena.run,edition=cultist_blast,conserve=plan)(signed['seed'],'beyond-gate',signed['actions'])
    verify('991784430-beyond-gate.json','ACT4_FURTHEST.json')
if __name__=='__main__':play()
