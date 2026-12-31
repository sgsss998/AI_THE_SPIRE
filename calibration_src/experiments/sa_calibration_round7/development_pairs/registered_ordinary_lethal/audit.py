from collections import Counter
from copy import deepcopy
from . import capture,candidate,causal
IDS={3401:('plain','nonlethal',0),7749:('plain','nonlethal',1),1187:('blast','no_explosion',0),5809:('specimen','no_specimen',20)}
def run():
    h=capture.HERE;d=capture.survey.d;sig=candidate.interface_signature().state_sha256
    routes=[];refs=[];guards=[]
    for i,(mode,control,follow) in IDS.items():
        c=d.read(h/f'CASE_{i}.json');a,b=(c[k]['rows'] for k in ('before','after'))
        slot=(c['action']-10)//10
        assert causal.eligible(a,b,slot)==mode
        for flag,why in [('has_horn','another_death_relic'),('queue','pending_queue'),('end_queued','turn_not_complete'),('turn_ended','turn_in_progress')]:
            assert not causal.eligible(a,dict(b,**{flag:True}),slot);guards.append([i,why])
        for flag in ('will_escape','escaping','half_dead'):
            temp=deepcopy(b);temp['rows'][slot][flag]=True;assert not causal.eligible(a,temp,slot);guards.append([i,flag])
        assert not causal.eligible(a,b,(slot+1)%len(b['rows']));guards.append([i,'different_target'])
        x={m:d.read(h/f'ORIGINAL_{i}_{m}.json') for m in ('present',control,'follow-'+str(follow))}
        for m in x:assert x[m]['status']=='settled' and x[m]['case']==d.sha(h/f'CASE_{i}.json')
        original=x['present']['rows'][1];altered=x[control]['rows'][1];enemies=lambda r:[(m['current_hp'],{p['id']:p['amount'] for p in m['powers']}) for m in r['actors']]
        u,v=enemies(original),enemies(altered)
        if mode=='plain':assert u[slot][0]==0<v[slot][0] and all(a==b for n,(a,b) in enumerate(zip(u,v)) if n!=slot)
        if mode=='blast':assert u[1][0]==5 and v[1][0]==33 and c['before']['rows']['rows'][slot]['max']==28
        if mode=='specimen':assert (u[1][1].get('Poison',0),v[1][1].get('Poison',0))==(4,0) and original['witness']['card'][2]==altered['witness']['card'][2]+1
        sample=[]
        for label,count in [('present',2),('follow-'+str(follow),3)]:
            p=h/'paired'/sig/f'{i}_{label}.json';pair=d.read(p);assert pair['signature']==sig and pair['original']==d.sha(h/f'ORIGINAL_{i}_{label}.json')
            assert len(pair['rows'])==count and all('differences' in row and not row['differences'] and not row['gaps'] for row in pair['rows'])
            sample.append(dict(label=label,steps=count,evidence=d.sha(p),original=pair['original']))
        r=h/'routes'/sig/f'{i:04}.json';route=d.read(r)
        assert route['old']==route['same_prefix']<route['actions'] and d.sha(r.with_name(r.stem+'.json.gz'))==route['route']
        refs.append(dict(index=i,kind=mode,slot=slot,real_cases=sample,contrast=control,contrast_sha256=d.sha(h/f'ORIGINAL_{i}_{control}.json'),measured=u,counterfactual=v))
        routes.append(route)
    windows=[]
    for i in (1187,3401):
        f=h/f'ORIGINAL_{i}_fade.json';n=d.read(f);ticks=n['last']['wait_updates']
        key=('screen','energy','hp','block','turn','queue','card_queue','has_action','hand','others')
        before=next(r for r in ticks if not r['queue'] and not r['card_queue'] and not r['has_action'] and r['corpse'])
        after=next(r for r in ticks if r['tick']>before['tick'] and not r['corpse'])
        span=[r for r in ticks if before['tick']<=r['tick']<=after['tick']+25]
        assert len(span)>=26 and after['dead'] and all(all(r[k]==before[k] for k in key) for r in span)
        windows.append(dict(index=i,first=before['tick'],cleared=after['tick'],last=span[-1]['tick'],until=after['timer'],powers=before['corpse'],file=d.sha(f)))
    d.write(h/'AUDIT.json',dict(wait_windows=windows,signature=sig,parent=candidate.base.interface_signature().state_sha256,real_decision_frames=20,real_contrasts=4,valid=refs,negative=guards,routes=routes))
    files=[p for p in h.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json']
    d.write(h/'FILES.json',{str(p.relative_to(h)):d.sha(p) for p in sorted(files)})
    print(sig,len(guards),Counter(r['reason'] for r in routes))
if __name__=='__main__':run()
