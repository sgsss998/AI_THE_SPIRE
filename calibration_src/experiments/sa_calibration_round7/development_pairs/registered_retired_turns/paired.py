from pathlib import Path
import json,sys
from ..following_combat.capture import replay,step
from ..registered_turn_casualties import diagnose as oracle
from . import original
from .later import TAIL
from ..registered_casualty_continuity import original as early
from ..registered_ordinary_lethal.capture import HERE as CASUALTY

def run(i,module,fixture=''):
    h=original.HERE;db=original.capture.d;folder=h/fixture
    if i in TAIL:
        from . import cohort
        route,_=cohort.record(i);path=early.STEPS[i]+TAIL[i]
        init=CASUALTY/f'CASE_{i}.json';archive=folder/f'ORIGINAL_{i}_present.json'
    else:
        init,route,_,path=original.origin(i)
        if module.__name__.endswith('on_a39'):
            from . import cohort
            route,_=cohort.record(i)
        archive=folder/f'ORIGINAL_{i}.json'
    if archive.is_file():doc=db.read(archive)
    else:
        archive=folder/f'ORIGINAL_{i}_diagnostic.txt';doc=json.loads(archive.read_text().splitlines()[0])
    baseline=original.read_packed(route);seq=baseline['inputs'][:-len(path)];e,s,f=replay(module,baseline['source_job'],seq)
    assert tuple(baseline['inputs'][-len(path):])==tuple(path)
    lookup={};rows=[]
    for j,r in enumerate(doc['rows']):
        if j:
            a=path[j-1]
            if not f.supported_actions[a]:break
            prior=f;f=step(s,f,a);assert not module.checks.audit_transition(prior,a,f)
        assert not module.checks.audit_frame(f)
        w=r['witness'];hand=list(w['hand']);snap=oracle.direct.prior.old.source.snapshot(e,f);other={}
        if r['screen']=='HAND_SELECT' and e._raw.hand_order.active:
            actual=e._raw.hand_order;physical=snap['piles'][0];hand=[None]*len(physical)
            if len(actual.remaining)==len(w['hand']) and len(actual.selected)==len(w['selected']):
                for slots,pile in ((actual.remaining,w['hand']),(actual.selected,w['selected'])):
                    if [lookup.get(c[0]) for c in pile]!=[physical[slot][1] for slot in slots]:other['selection_instances']=[list(slots),pile]
                    for slot,c in zip(slots,pile):hand[slot]=c
            if any(c is None for c in hand):hand=list(w['hand']);other['selection_order']='native and model have different hand selections'
        if j:
            for cards,real in zip((*snap['piles'][:3],snap['exhaust']),(hand,w['discard'],w['draw'],w['exhaust']),strict=True):
                if len(cards)!=len(real):continue
                for card,native in zip(cards,real):
                    if (native[0] not in lookup and card[1] not in lookup.values() and native[1:3]==[snap['names'][card[0]-1],card[2]]
                        and native[1] in ('Slimed','Dazed','Wound','Shiv')):
                        lookup[native[0]]=card[1]
        dif,rights=oracle.compare(e,f,dict(r,witness=dict(w,hand=hand)),lookup,j==0)
        rows.append(dict(step=len(seq)+j,command=r['command'],rights=rights,differences=dict(dif,**other)))
    sig=module.interface_signature().state_sha256;folder=h/'paired'/sig/fixture;folder.mkdir(parents=True,exist_ok=True)
    db.write(folder/f'{i}.json',dict(index=i,signature=sig,source=db.sha(archive),route=db.sha(route),initial=db.sha(init),
        status=doc['status'],expected=len(path)+1,original_decisions=len(doc['rows']),actual=len(rows),rows=rows,instances=lookup))
    print(i,doc['status'],len(rows),[(r['step'],list(r['differences'])) for r in rows if r['differences']],flush=True)

if __name__=='__main__':
    if sys.argv[1]=='base':module=original.capture.edition
    elif sys.argv[1]=='a39':from . import on_a39 as module
    else:from . import candidate as module
    for arg in sys.argv[2:]:
        a,_,variant=arg.partition('/');run(int(a),module,variant)
