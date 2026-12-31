from pathlib import Path
from dataclasses import replace
from ..gremlin_leader.verify import at,step
from ..natural.run import read,write,replay
from ...death_family import session as family
from . import candidate
from .session import original_corpses
from experiments.sa_calibration_round3.fresh.replay import model
HERE=Path(__file__).resolve().parent

def run():
    r=read(HERE/'OPENING.json');seed=r['seed'];line=r['actions'];branches=[]
    for target in (0,3,4):
        e,s,prior=at(candidate,seed,line[:-1]);f=step(s,prior,line[-1]);m=model(f,e);legal=[a for a,b in enumerate(f.supported_actions) if b]
        assert len(m['enemies'])==5 and [i for i,row in enumerate(m['enemies']) if row[1]>0]==read(HERE/'RETAIL.json')['live_positions']
        assert not any(20<=a<40 or 80<=a<90 for a in legal)
        source=next(a%10 for a in legal if 10<=a<20 and m['hand'][a%10][0]=='Flying Knee')
        aid=10+target*10+source;g=step(s,f,aid);new=model(g,e)
        died=[i for i,(a,b) in enumerate(zip(m['enemies'],new['enemies'])) if a[1]!=b[1]]
        assert target in died
        # A Thousand Cuts can additionally damage the survivors; the targeted strike must account for extra damage.
        hits=[a[1]-b[1] for a,b in zip(m['enemies'],new['enemies'])]
        assert hits[target]>max(hits[j] for j in (0,3,4) if j!=target)
        assert hits[1:3]==[0,0] and [x[2] for x in m['enemies'][1:3]]==[15,22]
        branches.append(dict(position=target,action=aid,hp_changes=hits))
    old=at(candidate.base,seed,line)[2];assert not any(old.supported_actions)
    q=read(HERE/'NATURAL.json');assert replay(q)
    write(HERE/'RESULT.json',dict(seed=seed,prefix=len(line),old_legal=0,corrected_legal=legal,physical=m['enemies'],
             target_checks=branches,continued=dict(inputs=len(q['actions']),end=q['end'],peak=q['peak'],replay=True)))
if __name__=='__main__':run()
