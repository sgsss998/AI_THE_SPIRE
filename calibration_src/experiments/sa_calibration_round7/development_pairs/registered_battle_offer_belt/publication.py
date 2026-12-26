"""Seal every original operation alongside its model comparison, whole games and explicit counterexamples."""
from collections import Counter
from . import original,source,edition
from ...background_native.offscreen_probe import RETAIL

def run():
    h=source.HERE;read,sha=source.files.read,source.files.sha;sig=edition.interface_signature().state_sha256;d=h/'replays'/sig
    manifest=dict(signature=sig,parent=source.parent.interface_signature().state_sha256,retail=RETAIL,
                  implementation={n:sha(h/n) for n in edition.FILES},tests={},native={},routes={})
    for name in ('source.py','original.py','causal.py','waits.py','paired.py','controls.py','campaign.py','public_cases.py','sweep.py','publication.py','release_check.py'):
        manifest['tests'][name]=sha(h/name)
    cases=source.cases();counts=Counter();stops={}
    assert len(cases)==4 and len({c['source'] for c in cases})==4
    for c in cases:
        i=c['index'];case=h/f'CASE_{i}.json';old=read(case);natural=d/f'NATURAL_{i}.json';gym=d/f'GYM_{i}.json';route=d/f'ROUTE_{i}.json.gz'
        g,n=read(gym),read(natural)
        assert old['parent']==manifest['parent'] and old['after']['gaps']==[source.GAP] and g['preverified']==c['step']
        assert n['signature']==g['signature']==sig and n['original']==old['source']==c['source'] and g['route']==n['route']==sha(route)
        assert not n['counts'] and not n['first_gaps'] and (g['ending'] or g['later_stop'])
        if g['ending']:
            assert n['reason']==g['ending'] and n['steps']==g['steps'] and n['incomplete']==0;counts['clean_games']+=1
        else:stops[i]=g['later_stop']
        counts['natural_steps']+=n['steps'];manifest['routes'][i]=dict(source=c['source'],case=sha(case),natural=sha(natural),gym=sha(gym),route=sha(route))
    positive=[]
    for i,mode,first,extra in original.jobs():
        tag='FAST' if any(z['id']=='FUNGI_BEAST' and not z['targetable'] and z['powers'] for z in read(h/f'CASE_{i}.json')['before']['rows']['rows']) else 'RETAIL'
        positive.append(h/f'{tag}_{i}_{mode}_{first}_{extra}.json')
    assert len(positive)==33 and len(set(positive))==33
    stationary=h/'RETAIL_6213_retain_0_-1.json';causal=h/'CAUSAL_FUNGI.json';idle=sorted(h.glob('DELAY_FUNGI_*.json'));assert len(idle)==5
    for p in positive+[stationary,causal]+idle:
        r=read(p);pair=d/('PAIR_'+p.name);z=read(pair)
        assert r['status']=='settled' and r['source']==RETAIL and z['original']==sha(p) and z['signature']==sig
        assert r['rows'][-1]['command']=='stop' and len(z['records'])==len(r['rows'])
        if p in idle:
            held=next(t for t in r['rows'] if t['command']=='hold')
            assert held['hold_trace']['samples']>=151 and (len(z['elapsed'])==1)==(held['screen']=='NONE')
            counts['wait_branches']+=1;counts['native_held_updates']+=held['hold_trace']['samples']
        counts['original_states']+=len(r['rows']);manifest['native'][p.name]=dict(raw=sha(p),paired=sha(pair),states=len(r['rows']),clock_changes=z['elapsed'])
    controls=read(d/'CONTROLS.json');assert controls['signature']==sig and {r['index'] for r in controls['cases']}=={c['index'] for c in cases}
    counts['negative_checks']=sum(len(r['rejected']) for r in controls['cases']);manifest['negative']=sha(d/'CONTROLS.json')
    targeted=read(d/'FOCUSED_GYM.json');assert targeted['signature']==sig and len(targeted['probes'])==8
    counts['focused_public_branches']=8;manifest['targeted_gym']=sha(d/'FOCUSED_GYM.json')
    manifest['origin_cohort']=read(h.parent/'registered_rooms_and_boss_gifts/AUDIT_367.json')['report_sha256']
    manifest['superseded']=sha(h/'SUPERSEDED.json')
    source.files.write(h/'FILES.json',manifest)
    result=dict(signature=sig,parent=manifest['parent'],manifest=sha(h/'FILES.json'),firsts=4,primary_branches=len(positive),supplementary=len(idle)+2,later_stops=stops,**counts)
    source.files.write(h/'RESULT.json',result);print(result,flush=True)
if __name__=='__main__':run()
