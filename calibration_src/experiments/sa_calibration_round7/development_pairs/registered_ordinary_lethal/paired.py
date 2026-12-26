from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_death_lifecycle import paired as prior
from ..registered_corpse_hand_selection.paired import inputs
from . import capture,candidate

NATIVE=dict(prior.NATIVE,GREMLIN_NOB='GremlinNob',CHOSEN='Chosen',CULTIST='Cultist',BYRD='Byrd',TASKMASTER='SlaverBoss')
def norm(k):
    n=prior.norm(k)
    return {'CORPSEEXPLOSIONPOWER':'CORPSEEXPLOSION','FLEX':'LOSESTRENGTH','ANGER':'ENRAGE'}.get(n,n)
compare=bind(prior.old.compare,NATIVE=NATIVE,norm=norm,session=SimpleNamespace(**dict(vars(prior.old.session),IDS=prior.ids)))
def check(arg):
    i,*m=arg.split('/');i=int(i);mode=m[0] if m else 'present'
    db=capture.survey.d;p=capture.HERE/f'ORIGINAL_{i}_{mode}.json';original=db.read(p)
    assert original['status']=='settled' and original['case']==db.sha(capture.HERE/f'CASE_{i}.json')
    c,a=inputs(i);e,s,f=prior.replay(candidate,c['job'],a[:-1]);lookup={};rows=[]
    for n,r in enumerate(original['rows']):
        if n:
            action=a[-1] if n==1 else int(mode[7:])
            if not f.supported_actions[action]:
                rows.append(dict(unavailable=action,gaps=f.action_gaps));break
            prev=f;f=prior.step(s,f,action)
            assert not candidate.checks.audit_transition(prev,action,f)
        assert not candidate.checks.audit_frame(f)
        dif,rights=compare(e,f,r,lookup,n==0)
        rows.append(dict(step=f.engine_steps,gaps=f.action_gaps,menu=rights,differences=dif))
    sig=candidate.interface_signature().state_sha256;folder=capture.HERE/'paired'/sig;folder.mkdir(parents=True,exist_ok=True)
    db.write(folder/f'{i}_{mode}.json',dict(index=i,mode=mode,signature=sig,original=db.sha(p),uuid=lookup,rows=rows))
    print(i,mode,[(r.get('gaps'),list(r.get('differences',{}))) for r in rows],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(check,sys.argv[1:]))
