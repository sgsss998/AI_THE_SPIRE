"""Bind all seven natural-input regressions to the same physical and original-game evidence."""
from collections import Counter
from . import cohort,on_a39,original
from ..registered_looter_terminal.audit import RETAIL,read_packed

VARIANTS={4568:'later',5809:'energy',5886:'exact',6058:'later',6362:'energy',6743:'exact',8853:'exact'}
def run():
    h=original.HERE;db=original.capture.d;sig=on_a39.interface_signature().state_sha256
    proof=h/'proofs'/sig/'PROOFS.json';phys=db.read(proof)
    assert phys['signature']==sig and {z['index'] for z in phys['cases']}==set(VARIANTS)
    outcomes=[];allfind=Counter()
    for row in phys['cases']:
        i=row['index'];variant=VARIANTS[i]
        src,old=cohort.record(i);old_stop=old['summary']['old']
        assert row['source']==db.sha(src) and row['turns'][1]==row['turns'][0]+1 and row['causal_pass']
        assert all(row[k] for k in ('same_live_actors','same_rng','same_other_state')) and not row['gaps']
        assert row['rejected_wrong_targets'] and any(z['reason']=='live' for z in row['rejected_wrong_targets'])
        assert all(not p for p in row['counterfactual_after'])
        native=h/variant/(f'ORIGINAL_{i}_present.json' if variant=='later' else f'ORIGINAL_{i}.json')
        n=db.read(native); assert n['source']==RETAIL and n['status']=='settled'
        paired=h/'paired'/sig/variant/f'{i}.json';p=db.read(paired)
        assert p['source']==db.sha(native) and p['route']==db.sha(src) and p['signature']==sig
        assert p['expected']==p['actual']==len(n['rows'])==len(p['rows'])
        last=p['rows'][-1]
        assert last['step']==old_stop
        earlier=[]; categories=Counter()
        for r in p['rows']:
            dif=r['differences']
            if dif:
                entries=[]
                for field,val in dif.items():
                    if field=='enemy_slots':
                        for j,(x,y) in enumerate(zip(val['sim'],val['original'],strict=True)):
                            if x!=y:
                                slots=[k for k,(xx,yy) in enumerate(zip(x,y,strict=True)) if xx!=yy]
                                cat='retired_actor_powers' if slots==[8] and x[4]==y[4]==False else 'live_or_other_actor_field'
                                entries.append(dict(cause=cat,slot=j,fields=slots,sim=x,original=y));categories[cat]+=1
                    else:entries.append(dict(cause=field,value=val));categories[field]+=1
                earlier.append(dict(step=r['step'],entries=entries))
        final=h/'a39_final'/'routes'/sig/f'{i:04}.json';out=db.read(final)
        gz=final.with_suffix('.json.gz');trace=read_packed(gz)
        assert out['old']==out['same_prefix']==old_stop and out['actions']>old_stop and trace['actions'][:old_stop]==old['inputs']
        assert out['route']==db.sha(gz) and trace['determinism']['matched'] and out['semantic'] is None
        outcomes.append(dict(index=i,first_stop=old_stop,actions=out['actions'],floor=out['floor'],terminal=out['reason'],
            following_gap=out['first_partial'],original=db.sha(native),original_rows=p['actual'],original_cards=len(p['instances']),
            paired=db.sha(paired),physical=db.sha(src),route=out['route'],target_matches=not last['differences'],
            target_differences=last['differences'],other_frames_with_findings=len(earlier),per_field=dict(categories),differences=earlier))
        allfind.update(categories)
    reference=db.read(h/'a39_final'/'routes'/sig/'1826.json')
    assert reference['old']==reference['same_prefix']==reference['actions']==198 and reference['gaps']==['death_boundary_unknown']
    db.write(h/'AUDIT.json',dict(signature=sig,previous=on_a39.base.interface_signature().state_sha256,
        retail=RETAIL,combined_physical=db.sha(proof),cases=outcomes,preexisting_findings=dict(allfind),
        target_matches=sum(x['target_matches'] for x in outcomes),seven_natural_routes=len(outcomes),
        other_frames_with_findings=sum(x['other_frames_with_findings'] for x in outcomes),sum_original_frames=sum(x['original_rows'] for x in outcomes),
        distinct_control=dict(index=1826,input='END_TURN',opens='RETAIN',actual_turn_change=False,still_stopped=True,route=reference['route'])))
    print(sig,[(x['index'],x['target_matches'],x['actions'],x['terminal']) for x in outcomes],flush=True)
if __name__=='__main__':run()
