from copy import deepcopy
from . import candidate, original, proof

def run():
    folder=original.HERE
    db=original.parent.direct.survey.d
    sig=candidate.interface_signature().state_sha256
    path=folder.parent/'registered_ordinary_lethal'/'CASE_8112.json'
    case=db.read(path)
    a,b=(case[k]['rows'] for k in ('before','after'))
    assert proof.victim(a,b)==1 and case['action']==170
    guards=[]
    for name in ('has_horn','has_specimen','card_queue','queue','end_queued','turn_ended','over'):
        assert proof.victim(a,dict(b,**{name:True})) is None
        guards.append(name)
    for name in ('escaping','half_dead','will_escape'):
        c=deepcopy(b)
        c['rows'][1][name]=True
        assert proof.victim(a,c) is None
        guards.append(name)
    for name,value in [('POISON',3),('CORPSE_EXPLOSION',1)]:
        c=deepcopy(a)
        c['rows'][1]['powers'][name]=value
        assert proof.victim(c,b) is None
        guards.append(name)
    assert proof.victim(a,dict(b,turn=a['turn'])) is None
    guards.append('same_turn')
    n=folder/'ORIGINAL_8112_corrected.json'
    ctl=folder/'ORIGINAL_8112_no_poison.json'
    yes,no=(db.read(p) for p in (n,ctl))
    assert yes['source']==no['source'] and yes['status']==no['status']=='settled'
    assert [r['command'] for r in yes['rows']]==[r['command'] for r in no['rows']]==['end','stop']
    y,z=(r['rows'][-1] for r in (yes,no))
    power=lambda m:{v['id']:v['amount'] for v in m['powers']}
    assert [v['current_hp'] for v in y['actors']]==[0,0,4]
    assert [v['current_hp'] for v in z['actors']]==[0,4,4]
    assert [power(v) for v in y['actors']]==[{}, {}, {'Thorns':15,'Poison':3}]
    assert [power(v) for v in z['actors']]==[{}, {'Thorns':15}, {'Thorns':15,'Poison':3}]
    assert y['witness']['ai'][-1]+1==z['witness']['ai'][-1]==13
    assert y['player']==z['player'] and y['player']['current_hp']==55 and y['player']['energy']==4
    assert y['witness']['powers']['Wraith Form v2']==-2 and y['witness']['powers']['Dexterity']==-7
    pair=db.read(folder/'PAIRED.json')
    routefile=folder/'routes'/sig/'8112.json'
    route=db.read(routefile)
    assert pair['signature']==sig and pair['original']==db.sha(n)
    assert [r['step'] for r in pair['rows']]==[477,478] and all(not r['differences'] and r['menu'] for r in pair['rows'])
    assert route['same_prefix']==route['old']==547 and route['actions']==687 and route['floor']==45
    assert route['gaps']==['death_boundary_unknown'] and route['route']==db.sha(routefile.with_suffix('.json.gz'))
    db.write(folder/'AUDIT.json',dict(signature=sig,parent=candidate.base.interface_signature().state_sha256,source_case=db.sha(path),
        positive=db.sha(n),negative=db.sha(ctl),guards=guards,comparison=db.sha(folder/'PAIRED.json'),full_route=route))
    db.write(folder/'FILES.json',{str(p.relative_to(folder)):db.sha(p) for p in sorted(folder.rglob('*')) if p.is_file()
        and '__pycache__' not in p.parts and p.name!='FILES.json'})
    print(sig,len(guards),route['actions'],flush=True)
if __name__=='__main__':run()
