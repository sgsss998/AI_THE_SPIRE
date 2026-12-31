from collections import Counter
from .baseline import HERE,campaign,cohort,inputs
from . import edition
def run():
    ids=[x['index'] for x in inputs()];retail=campaign.read(HERE/'ORIGINAL.json');live=campaign.read(HERE/'LIVE_ORIGINAL.json')
    authority={r['index']:r for r in retail['rows']};full={r['index']:r for r in live['rows']}
    outcome=Counter();next_stops=[];clean=0;branches=0;actions=0;rows=[]
    signature=edition.interface_signature().state_sha256
    for i in ids:
        prior=campaign.read(HERE/'cases'/f'{i}.json');diag=campaign.read(HERE/'diagnostics'/f'{i}.json')
        fork=campaign.read(HERE/'branches'/f'{i}.json');route=campaign.read(HERE/'routes'/f'{i}.json')
        assert prior['status']=='still_blocked' and all(h['same'] for h in diag['hits']) and authority[i]['retail_strength']==full[i]['strength']==diag['hits'][0]['strength']
        assert fork['signature']==route['signature']==signature and {r['a'] for r in fork['rows']}==set(diag['public'])
        assert route['after']['repeat']
        if not route['old_prefix']:
            original=campaign.read(cohort.HERE/'cases'/f'{i}.json')['prefix']
            changed=next(n for n,(a,b) in enumerate(zip(original,route['inputs'])) if a!=b)
            parent=campaign.read(HERE/f'PARENT{i}.json')
            assert parent['actions'][:changed+1]==route['inputs'][:changed+1]
        result=route['after'];outcome[result['reason']]+=1;clean+=int(not result['flagged']);branches+=len(fork['rows']);actions+=len(route['inputs'])
        if result['reason']!='loss':next_stops.append(dict(index=i,floor=result['floor'],cause=result['cause']))
        rows.append(dict(index=i,seed=route['job']['seed'],old_floor=prior['floor'],source=authority[i]['source'],retail_strength=full[i]['strength'],
                    automatic_prefix=route['old_prefix'],previous=route['old_steps'],now=len(route['inputs']),physical_actions=len(fork['rows']),end=result['reason'],end_floor=result['floor'],next_issue=result['first_partial']))
    campaign.write(HERE/'RESULT.json',dict(edition=signature,parents=campaign.read(HERE/'BASELINE.json')['signature'],source='29 retained angry_gremlin cases within 162 v78 flagged deaths',cases=29,retail=29,forced_prefixes=29,automatic_prior_prefixes=sum(r['automatic_prefix'] for r in rows),legal_clones=branches,actions=actions,clean=clean,terminals=outcome,remaining=next_stops,rows=rows))
    campaign.write(HERE/'FILES.json',{str(p.relative_to(HERE)):campaign.sha(p) for p in sorted(HERE.rglob('*')) if p.is_file() and p.name!='FILES.json' and p.suffix in ('.json','.cpp','.java','.py','.md')})
    print(signature,branches,actions,clean,outcome,flush=True)
if __name__=='__main__':run()
