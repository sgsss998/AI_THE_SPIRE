from copy import deepcopy
from . import candidate,session
from .paired import HERE,original

def run():
    h=HERE;d=original.source.survey.campaign
    sig=candidate.interface_signature().state_sha256
    fallback=candidate.wrap(candidate.base.wrap(original.previous)).interface_signature().state_sha256
    groups=[];negative=[]
    for i,key,partial in ((8100,sig,[273,274,275]),(6382,fallback,[156])):
        old=original.source.HERE;case=d.read(old/f'CASE_{i}.json')
        native=old/f'ORIGINAL_{i}.json';r=d.read(native);p=h/'paired'/key/f'{i}.json';match=d.read(p)
        assert r['status']=='settled' and match['signature']==key and d.sha(native)==match['source']
        actual=r['rows'][-1];rows=match['rows'];final=rows[-1]
        assert not final['gaps'] and not final['differences'] and final['menu']
        assert [a['id'] for a in actual['actors']]==['SpikeSlime_M','SpikeSlime_L','SpikeSlime_M','SlimeBoss','AcidSlime_L']
        assert [a['is_gone'] for a in actual['actors']]==[False,True,False,True,True]
        assert actual['actors'][-1]['intent']=='UNKNOWN' and actual['actors'][-1]['powers']==[]
        assert [x['step'] for x in rows if x['differences']]==partial
        assert all('menu' not in x['differences'] for x in rows)
        assert all(set(x['differences'])<={'actors','split_power'} for x in rows)
        raw=case['after']['hidden'];z=case['final_vectors'];original_rows=[tuple(v) for v in z];assert session.acid(raw,original_rows)
        for name in ('slot','id','max','hp','move_name'):
            bad=deepcopy(raw);bad['rows'][2][name]=('UNKNOWN' if name=='move_name' else -1)
            assert not session.acid(bad,original_rows);negative.append([i,name])
        routefile=h/'routes'/sig/f'{i:04}.json';route=d.read(routefile)
        assert route['route']==d.sha(routefile.with_suffix('.json.gz'))
        if i==8100:assert route['same_prefix']==route['old']==283 and route['actions']==285
        else:assert route['same_prefix']==103 and route['old']==157
        groups.append(dict(index=i,signature=key,original=d.sha(native),paired=d.sha(p),original_inputs=len(r['rows'])-1,
            full_menu=final['menu'],earlier_projected_power_differences=partial,route=route))
    d.write(h/'AUDIT.json',dict(signature=sig,historical_parent=fallback,parent=candidate.base.interface_signature().state_sha256,
        groups=groups,negative=negative))
    d.write(h/'FILES.json',{str(p.relative_to(h)):d.sha(p) for p in sorted(h.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json'})
    print(sig,fallback,len(negative),flush=True)
if __name__=='__main__':run()
