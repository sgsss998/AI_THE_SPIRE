"""Replay the genuine opening and target each physical original actor with a published action."""
from experiments.sa_calibration_round3.fresh.replay import model
from experiments.sa_calibration_round6.reference import read,write
from experiments.ordinary_reward_hooks193.audit import dump
from ..gremlin_leader.verify import at,step
from ..natural.run import HERE as NAT
from . import candidate,with_torches as ed,original
HERE=original.HERE

def probe(seed,line,active):
    e,s,f=at(ed,seed,line);m=model(f,e);rows=m['enemies'];legal=m['supported'];tests=[]
    for target in active:
        for a in (a for a in legal if 10+target*10<=a<20+target*10):
            e,s,f=at(ed,seed,line);before=model(f,e);after=model(step(s,f,a),e);diff=[]
            for j,(x,y) in enumerate(zip(before['enemies'],after['enemies'])):
                if sum(x[1::2])>sum(y[1::2]):diff.append(j)
            if diff==[target]:
                tests.append(dict(target=target,action=a,card=before['hand'][a%10],before=rows,after=after['enemies']));break
        else:raise AssertionError((target,rows,legal))
    return dict(legal=legal,actors=rows,targets=tests)

def run():
    r=read(NAT/'preserved-2185838190025345468/w140.json');seed=r['seed'];line=r['actions']
    e,_,f=at(candidate.city,seed,line);old=model(f,e)
    assert not old['supported'] and old['enemies'][0][1]==old['enemies'][1][1]==0
    opening=probe(seed,line,[0]);assert opening['actors']==[['thecollector',300,300,0]]
    assert not any(20<=a<60 for a in opening['legal'])
    full=probe(seed,line+[170],[0,1,2])
    assert [row[0] for row in full['actors']]==['torchhead','torchhead','thecollector']
    old_death=read(HERE/'from-start-100-6.json');z,_,empty=at(candidate,seed,old_death['actions']);assert not any(empty.supported_actions)
    e,s,f=at(ed,seed,old_death['actions']);m=model(f,e);assert m['supported'] and m['enemies'][0][1]==0
    assert not any(10<=a<20 for a in m['supported'])
    torch_class='monsters.city.TorchHead'
    assert 'die()V' not in dump((torch_class,))[torch_class]
    original.run()
    write(HERE/'RESULT.json',dict(seed=seed,prefix=len(line),original_legal=old['supported'],original_visible=old['enemies'],opening=opening,
           after_summons=full,dead_torch=dict(physical=m['enemies'],old_legal=[],new_legal=m['supported'],prefix=len(old_death['actions'])),
           retail=read(HERE/'RETAIL.json'),source='natural/preserved-2185838190025345468/w140.json'))
    print('opening and four physical target tests passed',flush=True)
if __name__=='__main__':run()
