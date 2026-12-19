"""Find the last living frame of the casualty preceding each of the six potion decisions."""
from concurrent.futures import ProcessPoolExecutor
from ..following_combat.capture import replay,step
from ..registered_unified_candidate import edition
from . import source

def capture(i):
    h=source.HERE;case=source.files.read(h/f'CASE_{i}.json');b=case['state'][0]
    job,old=source.original.registration(source.original.FOLDER/f'{i:04}.json.gz');route=old['actions']
    floor=int(b['stats'][3]);expected=[m['id'] for m in b['rows']['rows']];dead=next(j for j,m in enumerate(b['rows']['rows']) if not m['hp'])
    e,s,f=replay(edition,job,[]);origin=None;cases=[]
    for j,a in enumerate(route):
        v=f.state.vector
        if v[3]==floor and v[7]:
            data=source.snapshot(e,f);xs=data['rows'].get('rows',[])
            if [m['id'] for m in xs]==expected:
                if xs[dead]['hp'] and xs[dead]['targetable']:
                    origin=(j,data);cases=[]
                if origin:cases.append(dict(j=j,a=a,page=data['page'],public=data['public'],inst=[x[1] for x in data['piles'][0]]))
        f=step(s,f,a)
    assert origin and cases and len(route)-origin[0]==len(cases)
    source.files.write(h/f'CAUSAL_{i}.json',dict(index=i,seed=job['seed'],start=origin[0],states=cases,before=origin[1],case=source.files.sha(h/f'CASE_{i}.json')))
    return i,[(x['a'],x['page']) for x in cases]
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        for r in pool.map(capture,source.cases()):print(r,flush=True)
