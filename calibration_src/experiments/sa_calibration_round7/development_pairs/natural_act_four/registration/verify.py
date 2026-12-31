"""Audit the 837 physical inputs against a chosen new parent and the original published edition."""
import json
import sys
from hashlib import sha256
from struct import Struct
from pathlib import Path
from importlib import import_module
from .. import arena,cultist_blast
from ....deep_state.natural import run as route
from experiments.sa_calibration_round3.fresh.replay import model
HERE=Path(__file__).resolve().parent
packed=Struct('<3652f')
def run(name):
    if name not in ('encounters','bandit'):raise ValueError(name)
    added=import_module(__package__+'.'+name)
    versions=[cultist_blast,added]
    q=json.loads((arena.HERE/'ACT4_FURTHEST.json').read_bytes())
    engines=[m.make_engine() for m in versions];play=[m.make_session(e) for m,e in zip(versions,engines,strict=True)]
    frames=[s.reset(q['seed'],ascension=20,final_act=True) for s in play]
    checked=dict(edition=added.__name__,signature=added.interface_signature().state_sha256,parent=added.parent.interface_signature().state_sha256,
                 seed=q['seed'],width=[len(frames[1].state.vector),len(frames[1].supported_actions)],first_public_difference=None,
                 first_block=None,submitted=0,different_frames=0,checks={'frames':0,'transitions':0},signature_trace=q['action_frames_sha256'])
    digests=[sha256(),sha256()]
    for i,a in enumerate([*q['actions'],None]):
        old,new=frames
        for h,f in zip(digests,frames,strict=True):
            h.update(packed.pack(*f.state.vector));h.update(bytes(f.supported_actions));h.update(bytes([int(f.done)]))
        if (old.state.vector,old.supported_actions,old.done)!=(new.state.vector,new.supported_actions,new.done):
            checked['different_frames']+=1
            if checked['first_public_difference'] is None:
                checked['first_public_difference']=dict(index=i,states=[j for j,(x,y) in enumerate(zip(old.state.vector,new.state.vector,strict=True)) if x!=y],
                    actions=[j for j,(x,y) in enumerate(zip(old.supported_actions,new.supported_actions,strict=True)) if x!=y],old=old.page,new=new.page)
        if i in (0,122,125,150,691,731,764,774,799,837):
            problems=added.checks.audit_frame(new)
            checked['checks']['frames']+=1
            if problems:checked.setdefault('audit_returns',[]).append(dict(index=i,frame=str(problems)))
        if a is None:break
        if not new.supported_actions[a]:
            checked['first_block']=dict(step=i,action=a,old=model(old,engines[0]),new=model(new,engines[1]));break
        frames=[route.step(s,f,a) for s,f in zip(play,frames,strict=True)];checked['submitted']+=1
        if i in (121,124,149,690,730,763,773,798,836):
            problems=added.checks.audit_transition(new,a,frames[1])
            checked['checks']['transitions']+=1
            if problems:checked.setdefault('audit_returns',[]).append(dict(index=i,transition=str(problems)))
    checked.update(physical_frame_digests=[h.hexdigest() for h in digests],ending=model(frames[1],engines[1]))
    arena.write(HERE/(name.upper()+'.json'),checked)
    print(name,checked['signature'],checked['submitted'],checked['different_frames'],checked['ending']['won'],checked['first_block'] is not None,flush=True)
if __name__=='__main__':run(sys.argv[1])
