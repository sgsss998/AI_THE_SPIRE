from copy import deepcopy
from collections import Counter
from . import capture,candidate,session
IDS=(4210,4303,5945,9152,9420)
def run():
    d=capture.survey.d;h=capture.HERE;sig=candidate.interface_signature().state_sha256;checks=[];routes=[];refs=[]
    for i in IDS:
        p=d.read(h/'paired'/sig/f'{i}.json');f=h/f'ORIGINAL_{i}.json';q=d.read(f)
        assert p['signature']==sig and p['original']==d.sha(f) and len(p['rows'])==len(q['rows'])==7
        assert all('differences' in x and not x['differences'] and not x['gaps'] for x in p['rows'])
        w=[r['witness'] for r in q['rows']];first,second=w[1]['hand'][:2]
        assert w[2]['selected'][0][0]==first[0] and w[3]['selected'][0][0]==second[0] and not w[4]['selected']
        assert w[5]['selected'][0][0]==w[4]['hand'][0][0] and w[5]['selected'][0][0] in [x[0] for x in w[6]['discard']]
        refs.append(dict(index=i,original=d.sha(f),pair=d.sha(h/'paired'/sig/f'{i}.json'),physical=len(p['objects']),first=first[:2],alternate=second[:2],discarded=w[5]['selected'][0][:2]))
        case=d.read(h/f'CASE_{i}.json');before=case['before'];a=before['rows'];rows=before['raw_rows']
        assert session.stable(a,rows);mut=[]
        for key,val in [('turn_ended',True),('in_battle',False),('over',True),('input',3),('physical_order',list(reversed(a['physical_order'])))]:
            assert not session.stable(dict(a,**{key:val}),rows);mut.append(key)
        for key in ('half_dead','escaping','will_escape'):
            other=deepcopy(a);other['rows'][0][key]=True;assert not session.stable(other,rows);mut.append(key)
        other=deepcopy(a);other['rows'][0]['max']+=1;assert session.identity(a)!=session.identity(other)
        checks.append(dict(index=i,rejected=[*mut,'replaced_instance']))
        route=d.read(h/'routes'/sig/f'{i:04}.json');assert route['old']==route['same_prefix']<route['actions'] and route['route']==d.sha(h/'routes'/sig/f'{i:04}.json.gz')
        routes.append(route)
    rejects=[]
    for i in (2949,3962,4704,6545,7156,9091,9822):
        case=d.read(h/f'CASE_{i}.json');b=case['before'];assert not session.stable(b['rows'],b['raw_rows'])
        rejects.append(dict(index=i,physical_order=b['rows']['physical_order']))
    report=dict(signature=sig,parent=candidate.base.interface_signature().state_sha256,real_frames=35,comparisons=refs,negative=checks,uncovered_compacted=rejects,policies=routes)
    d.write(h/'AUDIT.json',report)
    data=[p for p in h.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json']
    d.write(h/'FILES.json',{str(p.relative_to(h)):d.sha(p) for p in sorted(data)})
    print(sig,len(refs),len(checks),len(rejects),Counter(r['reason'] for r in routes))
if __name__=='__main__':run()
