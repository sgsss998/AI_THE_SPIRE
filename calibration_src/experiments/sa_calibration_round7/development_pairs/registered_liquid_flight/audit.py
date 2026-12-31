"""Bind the native trials, both training entry points, timed-operation receipts and policy reruns."""
from pathlib import Path
from ... import campaign
from ..following_combat.capture import replay,step
from ..registered_hand_bottle_rules.bark import receipts
from ..registered_liquid_return_family import source
from . import edition,geometry

HERE=Path(__file__).resolve().parent

def run():
    signature=edition.interface_signature()
    sig=signature.state_sha256
    previous=source.HERE
    natural=campaign.read(HERE/'NATURAL.json'); gym=campaign.read(HERE/'GYM.json');paid=campaign.read(HERE/'PAID.json')
    known=campaign.read(HERE/'COUNTEREXAMPLE.json')
    assert natural['signature']==gym['signature']==paid['signature']==known['sha']==sig
    assert sorted((x['position'],x['mode'],x['cost']) for x in known['results'])==[(3,'fast',0),(4,'early',0),(4,'fast',1),(4,'grid',0)]
    assert [x['final_menu'] for x in gym['cases']]==[[170],[12,22,32,170],[12,22,32,170]]
    assert [(x['pos'],x['cost'],x['damage']) for x in paid['cases']]==[(3,0,6),(4,1,6)]
    for x in paid['cases']:
        p=previous/f"SOUL_1301_{x['pos']}_1.json";real=campaign.read(p)
        assert x['native']==campaign.sha(p) and real['status']=='settled' and real['actual_energy_spent']==x['cost'] and not any(r['diff'] for r in x['rows'])
    corpus=[];corpse=[]
    case_paths=sorted((HERE/'paired'/sig).glob('*.json'))
    for p in case_paths:
        row=campaign.read(p);i=row['index'];j=row['chosen']
        real=HERE/f'ORIGINAL_CAUSAL_{i}_{j}.json'
        assert row['signature']==sig and row['source']==campaign.sha(real) and campaign.read(real)['status']=='settled'
        assert all(not state['differences'] and not state['gaps'] for state in row['states'])
        corpus.append(dict(index=i,chosen=j,states=len(row['states']),source=campaign.sha(real),comparison=campaign.sha(p)))
        for state in row['states']:
            for d in state['corpse_power_differences']:corpse.append(dict(index=i,step=state['step'],difference=d))
    assert len(corpus)==10 and sum(r['states'] for r in corpus)==39 and [(r['index'],r['step']) for r in corpse]==[(2687,107),(2687,108)]
    assert len(natural['cases'])==6 and sum(r['reason']=='loss' for r in natural['cases'])==4
    assert all(r['different_prefix'] is None and r['first_semantic'] is None and (r['first_partial'] is None or r['first_partial']>r['old']) for r in natural['cases'])
    waits=[];job,route=source.original.registration(source.original.FOLDER/'1301.json.gz')
    for grid in (False,True):
        e,s,f=replay(edition,job,route['actions'][:-2])
        if grid:f=step(s,f,70)
        after=step(s,f,223)
        with geometry.for_runtime(edition),geometry.using(signature):
            shape=geometry.describe(signature)
            receipt=receipts.note(f,223,after,0,geometry)
            row=dict(model_interface=dict(width=shape.width,version=shape.version,actions=shape.actions,observation=shape.width),actions=[223],extended_actions=[receipt])
            del row['model_interface']['width']
            receipts.verify_extra(row,shape,lambda *_:False)
        waits.append(dict(page=f.page,**receipt))
    fixed=[HERE/s for s in (*edition.FILES,'campaign.py','causal.py','retail.py','paid.py','known.py','gym_check.py','natural.py','audit.py','energy.cpp','../registered_hand_bottle_rules/bark/receipts.py')]
    evidence=[previous/p for p in ('WAIT_2687.json','WAIT_1301_4.json','GRID_WAIT_1301_4.json',*[f'SOUL_1301_{j}_{a}.json' for j in (3,4) for a in (0,1)])]
    evidence+=list(HERE.glob('ORIGINAL_CAUSAL_*.json'))+case_paths+[HERE/f for f in ('NATURAL.json','PAID.json','GYM.json','COUNTEREXAMPLE.json')]
    import os
    files={os.path.relpath(p,HERE):campaign.sha(p) for p in fixed+evidence}
    campaign.write(HERE/'FILES.json',dict(signature=sig,files=files))
    campaign.write(HERE/'AUDIT.json',dict(signature=sig,manifest=campaign.sha(HERE/'FILES.json'),paired=corpus,raw_corpse=corpse,wait_controls=waits,outcomes=natural['cases']))
    print(sig,len(corpus),len(waits),len(files))
if __name__=='__main__':run()
