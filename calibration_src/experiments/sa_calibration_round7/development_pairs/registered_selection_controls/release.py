"""Pin the runtime, the original first decisions, original room bytes and all public Gym receipts."""
from collections import Counter
from pathlib import Path
import gzip,json
from . import edition,complete,source,timing,exhaust,queue_check
from ...background_native.offscreen_probe import RETAIL
from ...deep_state.roster_offers.gate import verify_extra

def corrected(name,w):
    return 'native' not in name and any(c[1] in ('Doubt','Shame') and c[3]==-3 for k in ('hand','draw','discard','exhaust') for c in w[k])

def run():
    h=source.HERE;sig=complete.interface_signature();d=h/'replays'/sig.state_sha256;sha=source.files.sha;read=source.files.read
    assert read(d/'PAIRED_ERRORS.json')==[]
    queue_check.run(d);cases=source.listed();expected=set(cases);seen=set();pairs={};excluded={};choices=Counter()
    for rr in sorted(h.glob('RETAIL_*.json')):
        r=read(rr);i,slot,mode,t=r['spec'];assert r['status']=='settled' and r['source']==RETAIL
        if corrected(rr.name,r['rows'][0]['witness']):
            new=mode.replace('later_','later_native_') if mode.startswith('later_') else 'native_'+mode
            target=rr.with_name(rr.name.replace('_'+mode+'_','_'+new+'_'));assert target.is_file();excluded[rr.name]=target.name;continue
        pr=d/rr.name.replace('RETAIL','PAIR');p=read(pr);assert p['signature']==sig.state_sha256 and p['original']==sha(rr) and len(p['rows'])==len(r['rows'])
        pairs[rr.name]=dict(original=sha(rr),pair=sha(pr),decisions=len(p['rows']));choices[mode]+=1
        if not mode.startswith('later_'):seen.add(i)
    assert seen==expected and len(excluded)==4
    routes={};unresolved={};counts=Counter();steps=0;passed=0
    with complete.geometry.for_runtime(complete),complete.geometry.using(sig):
        shape=complete.geometry.describe(sig)
        for i in sorted(cases):
            c=cases[i];route=d/f'ROUTE_{i}.json.gz';r=json.loads(gzip.decompress(route.read_bytes()));n=read(d/f'NATURAL_{i}.json');g=read(d/f'GYM_{i}.json')
            assert n['signature']==g['signature']==sig.state_sha256 and n['same_old_prefix'] and n['first_gaps']==[] and not n['counts']
            assert r['determinism']['matched'] and r['audited_process_sha256']==n['process_receipt'] and sha(route)==n['route']==g['route'] and n['original']==c['source_route']
            timing.verify_extra(r,shape,verify_extra)
            if g['external_boundary']:unresolved[i]=g['external_boundary']
            else:assert g['ending']=='loss' and not n['incomplete'] and g['verified_through']==len(r['actions']);passed+=1
            routes[i]=dict(original=n['original'],case=sha(h/f'CASE_{i}.json'),route=sha(route),gym=sha(d/f'GYM_{i}.json'),summary=sha(d/f'NATURAL_{i}.json'),process=n['process_receipt'])
            counts[r['reason']]+=1;steps+=len(r['actions'])
    assert set(unresolved)=={1955,9980} and passed==30 and len(cases)==32 and steps==6430
    ev=['source.py','original.py','paired.py','landing.py','downstream.py','complete_paired.py','complete_natural.py','complete_gym_check.py','gym_check.py','natural.py','release.py','queue_check.py','scope_check.py','exhaust_check.py']+[p.name for pattern in ('CAUSAL_*.json','TRACE_*.json','LATER_*.json') for p in h.glob(pattern)]+[str(p.relative_to(h)) for p in (d/'SCOPE_CHECK.json',d/'EXHAUST_CHECK.json',d/'QUEUES.json',d/'PAIRED_ERRORS.json')]
    m=dict(signature=sig.state_sha256,card_picker_signature=edition.interface_signature().state_sha256,base=edition.parent_edition.interface_signature().state_sha256,
        files={n:sha(h/n) for n in sorted(set(edition.FILES+exhaust.FILES))},evidence={n:sha(h/n) for n in ev},retail=RETAIL,branches=pairs,superseded_source_snapshots=excluded,routes=routes)
    source.files.write(h/'FILES.json',m)
    base=Counter(read(h/f'CASE_{i}.json')['menu']['task'] for i in expected)
    result=dict(signature=sig.state_sha256,manifest=sha(h/'FILES.json'),base=m['base'],retail=RETAIL,first_complete=32,groups=dict(base),
        original_branches=len(pairs),original_decisions=sum(x['decisions'] for x in pairs.values()),types_by_mode=dict(choices),original_first_potion_types=18,later_potion_types=['Fire Potion','Energy Potion'],
        same_old_prefixes=32,all_actions=steps,whole_public_games_without_gaps=passed,other_later_stops=unresolved,route_reasons=dict(counts),
        earlier_34_overlap=[],earlier_6_liquid_overlap=[],original_exhaust_animation='Physical id 15 at 0 after confirmation, 3 after settling, equal next turn with immediate end or wait.')
    source.files.write(h/'RESULT.json',result);print(result,flush=True)
if __name__=='__main__':run()
