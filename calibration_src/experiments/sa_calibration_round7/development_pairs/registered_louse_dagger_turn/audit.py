from copy import deepcopy
import json,gzip
from . import candidate,native,check_guardian,check_louse
from ..registered_looter_terminal.audit import read_packed

def run():
    h=native.HERE;db=native.previous.campaign.files;sig=candidate.interface_signature().state_sha256
    base=h.parent/'registered_combat_and_merchant_gifts/originals/19.json.gz';full=h/'originals/19.json.gz'
    old,now=(read_packed(p) for p in (base,full))
    assert now['signature']['state_sha256']==sig and old['signature']['state_sha256']==candidate.base.interface_signature().state_sha256
    assert now['journal_sha256']==old['journal_sha256']==db.sha(native.ROOT/'ACTIONS.jsonl')
    assert now['naturally_replayed'] and now['field_group_checks']==old['field_group_checks']==4892
    assert now['checked_original_inputs']==now['original_inputs']==265 and now['timer_mismatches']==0
    assert [(z['index'],z['phase']) for z in old['raw_exact_differences']]==[(151,'after'),(152,'before'),(152,'after'),(153,'before'),(265,'after')]
    remaining=now['raw_exact_differences'];assert remaining==now['unbound_or_different']==[old['raw_exact_differences'][-1]]
    assert remaining[0]['fields']=={'incoming':{'original':[[-1,1]],'model':[[36,1]]}}
    terminal,=now['terminal_pairs'];assert terminal['native']==terminal['model']
    assert terminal['native']==dict(hp=0,max_hp=66,gold=120,floor=16,act=1,won=False)
    archive=h.parent/'registered_emerald_comparison/ORIGINAL_RANDOM19.tar.gz'
    import tarfile
    with tarfile.open(archive) as pack:
        launch=json.load(pack.extractfile('launch.json'))
        seed=json.load(pack.extractfile('SEED.json'))
        assert launch['seed_argument'] is None and seed['seed_argument'] is None and seed['seed']==now['seed']
        from hashlib import sha256
        assert sha256(pack.extractfile('ACTIONS.jsonl').read()).hexdigest()==now['journal_sha256']
    m=db.read(h/'MODEL.json');assert m['signature']==sig and m['route']==db.sha(base) and m['journal']==now['journal_sha256']
    actual=[];reject=[]
    for b in m['louse']:
        p=h/f"ORIGINAL_louse_{b['slot']}.json.gz";o=read_packed(p);actual.append(dict(file=db.sha(p),**check_louse.verify(b,o,m['journal'])))
        for k in ('curl','hp','block'):
            bad=deepcopy(b);bad['states'][1]['actors'][b['slot']][k]+=1
            try:check_louse.verify(bad,o,m['journal'])
            except AssertionError:reject.append([b['slot'],k])
            else:raise ValueError(('invalid louse accepted',k))
    end=[]
    for b in m['guardian']:
        p=h/f"ORIGINAL_guardian_{b['delta']}.json.gz";o=read_packed(p);end.append(dict(file=db.sha(p),**check_guardian.check(b,o,m['journal'])))
        for k,v in [('hp',-3),('ai',[]),('powers',{}),('move','NONE')]:
            bad=deepcopy(b);bad['after'][k]=v
            try:check_guardian.check(bad,o,m['journal'])
            except AssertionError:reject.append([b['delta'],k])
            else:raise ValueError(('invalid terminal accepted',k))
    db.write(h/'AUDIT.json',dict(signature=sig,original_seed=now['seed'],archive=db.sha(archive),journal=m['journal'],parent=db.sha(base),compared=db.sha(full),
        checks=4892,inputs=265,raw_remaining=remaining,terminal=terminal,louse=actual,guardian=end,rejected=reject,unexplained=0))
    db.write(h/'FILES.json',{str(p.relative_to(h)):db.sha(p) for p in sorted(h.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json'})
    print(sig,len(actual),len(end),len(reject),flush=True)
if __name__=='__main__':run()
