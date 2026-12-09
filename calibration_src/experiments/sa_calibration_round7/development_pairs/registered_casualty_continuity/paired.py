from concurrent.futures import ProcessPoolExecutor
from . import original,candidate
from ..registered_turn_casualties import diagnose as comparator
from ..registered_corpse_hand_selection.paired import inputs
from ..following_combat.capture import replay,step
import sys
def run(i):
    h=original.HERE;db=original.parent.direct.survey.d;p=h/f'ORIGINAL_{i}_present.json';n=db.read(p)
    c,old=inputs(i);e,s,f=replay(candidate,c['job'],old[:-1]);mapping={};res=[];fresh=[]
    assert n['status']=='settled' and n['setup']['commands']==[*map(original.command,original.STEPS[i]),'stop']
    for j,r in enumerate(n['rows']):
        if j:
            a=original.STEPS[i][j-1]
            assert f.supported_actions[a],(j,a,f.action_gaps)
            prev=f;f=step(s,f,a);assert not candidate.checks.audit_transition(prev,a,f)
        assert not candidate.checks.audit_frame(f)
        snap=comparator.direct.prior.old.source.snapshot(e,f);w=r['witness'];hand=w['hand']
        other={}
        if r['screen']=='HAND_SELECT':
            order=e._raw.hand_order
            assert order.active and len(order.remaining)==len(w['hand']) and len(order.selected)==len(w['selected'])
            physical=snap['piles'][0];hand=[None]*len(physical)
            for label,slots,parts in [('offered',order.remaining,w['hand']),('selected',order.selected,w['selected'])]:
                if [physical[k][1] for k in slots]!=[mapping.get(z[0]) for z in parts]:other[label]=(list(slots),parts)
                for slot,z in zip(slots,parts):hand[slot]=z
        if j and i==1826:
            for off,z in enumerate(w['discard']):
                if z[0] not in mapping and z[1]=='Slimed' and off==len(w['discard'])-1:
                    actual=snap['piles'][1][off];assert snap['names'][actual[0]-1]=='Slimed' and actual[1] not in mapping.values()
                    mapping[z[0]]=actual[1];fresh.append([z[0],actual[1]])
        dif,menu=comparator.compare(e,f,dict(r,witness=dict(w,hand=hand)),mapping,j==0)
        dif.update(other);res.append(dict(step=f.engine_steps,command=r['command'],page=r['screen'],menu=menu,differences=dif))
    sig=candidate.interface_signature().state_sha256;folder=h/'paired'/sig;folder.mkdir(exist_ok=True,parents=True)
    db.write(folder/f'{i}.json',dict(index=i,signature=sig,original=db.sha(p),rows=res,instances=mapping,fresh=fresh))
    print(i,[(r['page'],list(r['differences'])) for r in res],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(run,map(int,sys.argv[1:])))
