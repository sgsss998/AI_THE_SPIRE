from collections import Counter
from copy import deepcopy
from . import candidate,causal,fields
def run():
    h=fields.HERE;db=fields.survey.d;sig=candidate.interface_signature().state_sha256;out=[];negative=[]
    for i,mode in [(1826,'no_horn'),(4568,'no_horn'),(6058,'no_specimen')]:
        case=db.read(h.parent/'registered_ordinary_lethal'/f'CASE_{i}.json')
        a,b=(case[k]['rows'] for k in ('before','after'));slot=causal.changed(a,b)
        assert slot is not None and case['action']==170
        for key in ('queue','card_queue','end_queued','turn_ended'):
            assert causal.changed(a,dict(b,**{key:True})) is None;negative.append([i,key])
        for key in ('half_dead','escaping','will_escape'):
            z=deepcopy(b);z['rows'][slot][key]=True;assert causal.changed(a,z) is None;negative.append([i,key])
        assert causal.changed(a,dict(b,turn=a['turn'])) is None;negative.append([i,'same_turn'])
        n=db.read(h/f'ORIGINAL_{i}_present.json');ctrl=db.read(h/f'ORIGINAL_{i}_{mode}.json')
        assert n['source']==ctrl['source'] and n['setup']['commands']==ctrl['setup']['commands']==['end','stop']
        before=n['rows'][0];after=n['rows'][1];other=ctrl['rows'][1];aw=after['witness'];cw=other['witness']
        if mode=='no_horn':
            assert [c[1:] for c in aw['hand'][:-1]]==[c[1:] for c in cw['hand']] and len(aw['hand'])==6
            effect=dict(extra_card=aw['hand'][-1][1],energy=after['player']['energy']);assert effect['energy']==other['player']['energy']==3
        else:
            pois=lambda r:[next((x['amount'] for x in m['powers'] if x['id']=='Poison'),0) for m in r['actors']]
            assert pois(after)==[0,3,3,5] and pois(other)==[0,3,3,3] and aw['card'][2]==cw['card'][2]+1
            effect=dict(poison=pois(after),without=pois(other),extra_random_calls=1)
        p=h/'paired'/sig/f'{i}.json';pair=db.read(p);assert pair['signature']==sig and pair['original']==db.sha(h/f'ORIGINAL_{i}_present.json')
        assert len(pair['rows'])==2 and all(not z['differences'] for z in pair['rows'])
        r=h/'routes'/sig/f'{i:04}.json';route=db.read(r);assert route['old']==route['same_prefix']<route['actions'] and route['route']==db.sha(r.with_name(r.stem+'.json.gz'))
        out.append(dict(index=i,slot=slot,original=pair['original'],control=db.sha(h/f'ORIGINAL_{i}_{mode}.json'),comparison=db.sha(p),original_effect=effect,route=route))
    db.write(h/'AUDIT.json',dict(signature=sig,parent=candidate.base.interface_signature().state_sha256,original_frames=6,control_frames=6,negative=negative,cases=out))
    db.write(h/'FILES.json',{str(p.relative_to(h)):db.sha(p) for p in sorted(h.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json'})
    print(sig,len(out),len(negative))
if __name__=='__main__':run()
