import gzip,hashlib,json
from pathlib import Path

def read(p):return json.loads(p.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(root):
    src=root/'SOURCE_3934.json';case=read(src)
    old=root.parent/'registered_343_reward_origins'/'INDIVIDUAL_OUTCOMES.json'
    past=read(old)
    assert past['distinct_cases']==10 and past['clean_ends_on_individual_candidates']==9
    assert [r['index'] for r in past['results'] if not r['clean_natural_end']]==[3934]
    assert read(root/'HOOK.json')['trigger']=='acquired card has curse color'
    natural=read(root/'NATURAL_3934.json')
    route=root/'ROUTE_3934.json.gz';r=json.loads(gzip.decompress(route.read_bytes()))
    assert sha(route)==natural['route'] and r['actions'][:353]==case['inputs']
    assert len(r['actions'])==433 and r['reason']=='loss' and r['engine_floor']==28
    assert r['determinism']['matched'] and r['trace_sha256']==r['determinism']['repeat_trace_sha256']
    assert r['seed']==case['job']['seed'] and r['strategy']==case['job']['strategy'] and r['process_rng']['process_initial_words']==case['job']['process_rng']['initial_words']
    assert natural['first_partial'] is None and natural['first_semantic'] is None and not natural['gaps'] and natural['incomplete']==0
    phys=read(root/'PHYSICAL_3934.json')
    assert phys['signature']==natural['signature'] and len(phys['cases'])==40
    assert {(z['position'],z['dropped']) for z in phys['cases']}=={(i,d) for i in range(20) for d in (True,False)}
    for row in phys['cases']:assert row['card']==case['offers'][row['position']]
    choices={}
    for name,pos in [('last',19),('middle',9),('discard',0)]:
        op=root/f'ORIGINAL_3934_{name}.json';o=read(op);proof=read(root/f'PAIRED_3934_{name}.json')
        assert o['start']==sha(src) and o['source']==read(root/'HOOK.json')['retail'] and o['status']=='settled'
        assert proof['native']==sha(op) and proof['signature']==natural['signature']
        old_bottle,new_bottle=(o['bottles'][key] for key in ('bottle_grid','bottle_after'))
        assert old_bottle['bound_uuid']==new_bottle['bound_uuid']==o['rows'][0]['deck'][12][2]
        assert old_bottle['bound_card']==new_bottle['bound_card']=='Neutralize' and old_bottle['flagged']==new_bottle['flagged']==[12]
        assert o['trace']['cancel_hidden'] and len(set(c[2] for c in o['trace']['physical']))==20
        assert [c[:2] for c in o['trace']['physical']]==case['offers']
        assert proof['selected'][:2]==case['offers'][pos] and o['rows'][-1]['deck'][:-1]==o['rows'][0]['deck']
        assert o['rows'][-1]['stats']==o['rows'][0]['stats']==[16,66,36,22]
        assert o['rows'][-1]['deck'][-1][:2]==case['offers'][pos]
        choices[name]=dict(slot=pos+1,card=case['offers'][pos][0],states=len(o['rows']))
    regression=[]
    for i in (3080,3335,3441,3637):
        check=read(root/f'REGRESSION_{i}.json')
        for b in check['branches']:
            path=root.parent/'registered_library_effects'/f"ORIGINAL_{i}_{b['branch']}.json"
            assert sha(path)==b['native'] and b['case']==i
            regression.append(dict(index=i,branch=b['branch'],states=b['states']))
    assert len(regression)==5 and sum(row['states'] for row in regression)==24
    return dict(signature=natural['signature'],original_branches=choices,physical_choices=40,legacy_original_branches=regression,
                natural=natural,previous_candidate_cohort_sha256=sha(old),ten_individual_clean_ends=True,integrated_367=False)

if __name__=='__main__':print(json.dumps(verify(Path(__file__).resolve().parent),indent=2))
