"""Recover each first unclassified settled death from the signed old policy batches."""
from collections import Counter
from pathlib import Path
import gzip,json
from silent_env.observation import schema
from ... import campaign
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'registered_inventory_controls'
NEW=HERE.parent/'registered_chests_and_transforms'
GAP='death_boundary_unknown'
def snapshot(v):
    enums=schema()['enums']
    names={name:{val+1:key for key,val in enums[name].items()} for name in ('MonsterId','CardId','RelicId','Potion')}
    units=[]
    for j,off in enumerate(range(993,1253,52)):
        if off in v:units.append(dict(slot=j,id=names['MonsterId'][v[off]],hp=int(v.get(off+1,0)),max=int(v.get(off+2,0)),block=int(v.get(off+3,0))))
    hand=[names['CardId'].get(v.get(1253+6*k)) for k in range(10)]
    return dict(actors=units,hand=hand,held=[names['RelicId'][v[k]] for k in range(32,112,2) if k in v],belt=[names['Potion'].get(v.get(17+k)) for k in range(int(v.get(16,0)))])
def group():
    marker=campaign.read(OLD/'AUDIT_367.json');roots=OLD/'cohort'/marker['signature']/marker['runner']/'routes'
    cases=[]
    for path in sorted(roots.glob('*.json.gz')):
        data=json.loads(gzip.decompress(path.read_bytes()));ident=data['identity'];r=data['row']
        partial=r['first_partial'] or {};stop=r['stop'] or {}
        if partial.get('after',{}).get('gaps')!=[GAP] or r['cause']!=[GAP]:continue
        if r['first_semantic'] and r['first_semantic']['step']<=partial['step']:continue
        assert ident['signature']==marker['signature'] and stop['step']==partial['step']==len(r['actions'])
        old,new=[snapshot(dict(stop[k]['state_nonzero'])) for k in ('before','after')]
        a=stop['action'];card=old['hand'][a%10] if 0<=a<60 else None
        lost=[unit['id'] for unit in new['actors'] if unit['hp']<=0]
        life=[unit['id'] for unit in new['actors'] if unit['hp']>0]
        cases.append(dict(index=ident['job']['index'],prefix=len(r['actions']),action=a,card=card,before_page=stop['before']['page'],
               after_page=stop['after']['page'],scene=stop['after']['scene'],dead=lost,live=life,old=old,new=new,route=campaign.sha(path),relative=str(path.relative_to(OLD)),job=ident['job']))
    assert len(cases)==52,len(cases)
    campaign.write(HERE/'SOURCE_52.json',dict(signature=marker['signature'],cases=cases))
    for c in cases:
        print(c['index'],c['before_page'],c['action'],c['card'],[x['id'] for x in c['old']['actors']],'->',c['dead'],c['live'])
if __name__=='__main__':group()
