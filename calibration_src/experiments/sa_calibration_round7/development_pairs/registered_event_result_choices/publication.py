"""Seal the same-signature runs, actual retail button traces, paired inventories, physical random states and rejection tests."""
from collections import Counter
from . import source,edition
from ...background_native.offscreen_probe import RETAIL

def run():
    sig=edition.interface_signature().state_sha256;h=source.HERE;d=h/'replays'/sig;read,sha=source.files.read,source.files.sha
    cases=source.cases();native={};routes={};stops={};rewards=Counter();totals=Counter()
    pos=read(h/'POSITIONS.json');control=read(d/'CONTROLS.json')
    assert control['signature']==sig and len(control['negative_cases'])==4 and read(h/'OBSERVED_METHODS.json')['retail']==RETAIL
    for c in cases:
        i=c['index'];case=read(h/f'CASE_{i}.json');base=case['parent'];n=read(d/f'NATURAL_{i}.json');g=read(d/f'GYM_{i}.json')
        assert case['after']['gaps']==[source.GAP] and base==source.parent.interface_signature().state_sha256
        assert n['signature']==g['signature']==sig and n['first_gaps']==[] and not n['counts'] and g['original_prefix']
        assert n['original']==c['source'] and g['route']==n['route']==sha(d/f'ROUTE_{i}.json.gz')
        if g['later_stop']:stops[i]=g['later_stop']
        else:assert g['ending']=='loss' and n['incomplete']==0 and g['steps']==n['steps'];totals['clean_public_games']+=1
        assert g['preverified']==c['step'];totals['policy_actions']+=n['steps']
        routes[i]=dict(old=c['source'],case=sha(h/f'CASE_{i}.json'),gym=sha(d/f'GYM_{i}.json'),natural=sha(d/f'NATURAL_{i}.json'),route=g['route'])
        for mode in (('keep','drop') if any(case['before']['belt']) else ('keep',)):
            p=h/f'ORIGINAL_{i}_{mode}.json';m=d/f'PAIRED_{i}_{mode}.json';r=read(p);s=read(m)
            assert r['case']==routes[i]['case'] and r['source']==RETAIL and r['status']=='settled' and s['signature']==sig and s['original']==sha(p)
            before,after,end=r['rows'][0],r['rows'][1],r['rows'][-1]
            assert before['event']==after['event']==r['start']['name'] and end['screen']=='MAP'
            assert list(map(int,r['start']['relic_rng']))==pos[str(i)]['pre']['relic'] and list(map(int,r['start']['rng']))==pos[str(i)]['pre']['misc']
            if mode=='drop':assert len(r['errors'])==1 and sum(row['command'] is not None and row['command'].startswith('potion discard ') for row in r['rows'])==1
            else:assert not r['errors']
            if c['event']=='BIG_FISH' and mode=='keep':rewards[after['relics'][-1][0]]+=1
            totals['retail_decision_states']+=len(r['rows']);native[p.name]=dict(raw=sha(p),paired=sha(m),post_gold=after['gold'],post_hp=after['hp'])
    assert len(native)==15 and len(rewards)==5 and sum(rewards.values())==8
    manifest=dict(signature=sig,parent=base,retail=RETAIL,b77_source=read(source.B77/'AUDIT_367.json')['report_sha256'],implementation={n:sha(h.parent.parent/n) for n in edition.FILES},
        evidence_code={n:sha(h/n) for n in ('source.py','position.py','original.py','peer.py','paired.py','controls.py','campaign.py','hooks.py','validate.py','publication.py','release_check.py')},
        observations={k:sha(h/k) for k in ('OBSERVED_METHODS.json','POSITIONS.json')},checks=sha(d/'CONTROLS.json'),retail_trials=native,routes=routes)
    source.files.write(h/'FILES.json',manifest)
    out=dict(signature=sig,parent=base,manifest=sha(h/'FILES.json'),firsts=len(cases),big_fish=8,world_of_goop=2,relic_outcomes=dict(rewards),retail_branches=len(native),
             negative_checks=sum(len(v['rejected']) for v in control['negative_cases']),later_stops=stops,**totals)
    source.files.write(h/'RESULT.json',out);print(out,flush=True)
if __name__=='__main__':run()
