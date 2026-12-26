"""Bind the production signature, same-policy outcomes, original traces, and remaining counterexamples."""
from pathlib import Path
import json
from . import candidate,source

def run():
    h=source.HERE;d=source.survey.campaign;signature=candidate.interface_signature().state_sha256
    passing=('1165','2261','2267','5691-retail','6115','6361')
    branches=('1165_12','1165_32','6115_26','6115_56')
    def original(spec):return d.read(h/f'ORIGINAL_{spec}.json')
    def pair(spec):
        path=list((h/'paired').glob('*/'+spec+'.json'))
        assert len(path)==1
        return d.read(path[0])
    summary=[]
    for spec in (*passing,*branches):
        u=pair(spec);o=original(spec)
        assert u['signature']==signature and u['source']==d.sha(h/f'ORIGINAL_{spec}.json') and o['status']=='settled'
        assert len(u['rows'])==len(o['rows']) and not any(r['differences'] or r['gaps'] for r in u['rows'])
        w=o['rows'][-1]['actors']
        assert len(w)==5 and len({q['id'] for q in w if not q['is_gone']})==2
        timeline=o['timeline'];arrival=next(k for k,t in enumerate(timeline) if len(t['actors'])==5)
        events=list(dict.fromkeys(v['action'] for v in timeline[arrival-10:arrival+3]))
        assert 'SpawnMonsterAction' in events and 'SuicideAction' in events
        summary.append(dict(spec=spec,steps=len(u['rows']),instances=u['instances'],events=events,first_five=arrival,original=u['source'],pair=d.sha(h/'paired'/signature/(spec+'.json'))))
    # Changing only the selected physical medium changes only its HP. Neither retired parent has a target binding.
    contrasts=[]
    for left,right,victims,removed in (('1165_12','1165_32',(0,2),4),('6115_26','6115_56',(1,4),6)):
        a,b=(original(k)['rows'] for k in (left,right))
        prev=[m['current_hp'] for m in a[-2]['actors']]
        deltas=[]
        for rows,chosen in ((a,victims[0]),(b,victims[1])):
            assert [m['current_hp'] for m in rows[-2]['actors']]==prev
            diff=[m['current_hp']-n for m,n in zip(rows[-1]['actors'],prev)]
            assert all(v==(-removed if j==chosen else 0) for j,v in enumerate(diff))
            deltas.append(diff)
        contrasts.append(dict(pair=[left,right],target_slots=victims,hp_delta=deltas))
    old=[]
    for spec in ('6382','8100'):
        u=pair(spec)
        assert u['rows'][-1]['gaps']==['death_boundary_unknown'] and u['rows'][-1]['differences']
        first=next(r for r in u['rows'] if r['differences'])
        old.append(dict(index=int(spec),version=u['signature'],first_step=first['step'],first=first['differences'],last=u['rows'][-1]['step']))
    routes=[d.read(h/'routes'/signature/f'{i:04}.json') for i in source.IDS]
    for row in routes:
        assert row['route']==d.sha(h/'routes'/signature/f"{row['index']:04}.json.gz")
    crossed=[r['index'] for r in routes if r['same_prefix']==r['old'] and r['actions']>r['old']]
    assert set(crossed)=={1165,2261,2267,5691,6115,6361}
    checks=d.read(h/'CONTROLS.json');assert len(checks)==2 and all(all(t['checks'].values()) for t in checks)
    native=original('5691-retail')['rows'][0]['actors'][0]
    assert (native['move_id'],native['last_move_id'],native['move_base_damage'],native['move_adjusted_damage'])==(1,2,38,38)
    outcome=dict(signature=signature,parent=candidate.base.interface_signature().state_sha256,validated_rows=sum(x['steps'] for x in summary),
                 controlled_runs=summary,controls=checks,target_pairs=contrasts,remaining=old,policies=routes,crossed=crossed)
    d.write(h/'AUDIT.json',outcome)
    files=[p for p in h.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.name!='FILES.json']
    d.write(h/'FILES.json',{str(p.relative_to(h)):d.sha(p) for p in sorted(files)})
    print(signature,len(summary),outcome['validated_rows'],crossed,len(files))
if __name__=='__main__':run()
