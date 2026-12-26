"""Keep raw animation differences and assess the action, physics, and whole-policy results separately."""
from collections import Counter
from . import candidate,survey
IDS=(3736,6226,7723,8846,9103,9937)
def run():
    h=survey.HERE;db=survey.d;sig=candidate.interface_signature().state_sha256
    routes=[];paired=[];fades=[];controls=[]
    for i in IDS:
        n=db.read(h/f'ORIGINAL_{i}_present.json')
        p=db.read(h/'paired'/sig/f'{i}_present.json');r=db.read(h/'routes'/sig/f'{i:04}.json')
        assert n['status']=='settled' and p['original']==db.sha(h/f'ORIGINAL_{i}_present.json') and all(not x['gaps'] for x in p['rows'])
        assert not p['rows'][0]['differences'] and r['same_prefix']==r['old']<r['actions']
        assert r['route']==db.sha(h/'routes'/sig/f'{i:04}.json.gz')
        diff=p['rows'][1]['differences'];raw=[]
        if diff:
            assert set(diff)=={'enemy_slots'}
            for slot,(a,b) in enumerate(zip(diff['enemy_slots']['sim'],diff['enemy_slots']['original'])):
                if a!=b:
                    assert a[:8]==b[:8] and not a[4] and a[1]==a[3]==0
                    raw.append(dict(slot=slot,kernel=a[8],native_first=b[8]))
        if raw:
            doc=db.read(h/f'ORIGINAL_{i}_fade.json');frames=doc['rows'][-1]['fade_updates']
            first=next(f for f in frames if not f['corpse']);earlier=[f for f in frames if f['tick']<first['tick']]
            assert earlier and first['dead'] and frames[-1]['corpse']=={}
            fades.append(dict(index=i,first_cleared=first['tick'],previous=earlier[-1],next=first,last=frames[-1]))
        routes.append(r);paired.append(dict(index=i,native=p['original'],physical=n['barrier'],first_raw_corpse_difference=raw))
    for i,mode,actual in [(3736,'nocurl',[(0,0),(13,0),(15,0)]),(7723,'nocurl',[(0,0),(6,0),(0,0)]),
                          (6226,'nochoke',[(3,12),(4,11)]),(8846,'noblock',[(0,0),(4,9)]),(9937,'nochoke',[(2,7),(12,0)])]:
        path=h/f'ORIGINAL_{i}_{mode}.json';r=db.read(path);assert r['status']=='settled'
        assert [(m['current_hp'],m['block']) for m in r['rows'][-1]['actors']]==actual
        controls.append(dict(index=i,change=mode,actors=actual,source=db.sha(path)))
    guards=db.read(h/'CONTROLS.json')
    assert len(guards)==6 and len(fades)==3
    out=dict(signature=sig,parent=candidate.base.interface_signature().state_sha256,source48=db.sha(h/'SOURCE_48.json'),
             retail_methods=db.sha(h/'RETAIL_METHODS.json'),cases=paired,raw_fades=fades,comparisons=controls,guards=guards,policies=routes)
    db.write(h/'AUDIT.json',out)
    files=[p for p in h.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json']
    db.write(h/'FILES.json',{str(p.relative_to(h)):db.sha(p) for p in sorted(files)})
    print(sig,len(routes),Counter(r['reason'] for r in routes),len(controls),len(fades))
if __name__=='__main__':run()
