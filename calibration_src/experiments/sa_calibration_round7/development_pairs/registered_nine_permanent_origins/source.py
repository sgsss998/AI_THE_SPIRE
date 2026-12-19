"""Recover the exact signed input, original trigger and physical deck rows for each remaining permanent picker."""
from pathlib import Path
import gzip,json
from ..registered_combat_and_merchant_gifts import edition as parent
from ..registered_permanent_grids.capture import snapshot
from ..following_combat.capture import replay,step
from ... import campaign as files
HERE=Path(__file__).resolve().parent
COHORT=HERE.parent/'registered_combat_and_merchant_gifts'
GAP='permanent_grid_task_origin_or_occurrence_binding_unverified'

def cases():
    d=next((COHORT/'cohort'/parent.interface_signature().state_sha256).glob('*/RESULT_0_of_1.json'))
    assert files.sha(d)==files.read(COHORT/'AUDIT_367.json')['report_sha256']
    report=files.read(d);assert len(report['rows'])==367
    out=[]
    for ref in report['rows']:
        i=ref['index'];p=d.parent/'routes'/f'{i:04}.json.gz';assert files.sha(p)==ref['record']
        data=json.loads(gzip.decompress(p.read_bytes()));r=data['row'];f=r['first_partial']
        if not f or f['after']['gaps']!=[GAP]:continue
        out.append(dict(index=i,job=data['identity']['job'],source=ref['record'],step=f['step'],prefix=r['actions'][:f['step']],transition=f))
    return out

def run():
    summary=[]
    for case in cases():
        i=case['index'];p=HERE/f'CASE_{i}.json'
        if not p.exists():
            e,s,f=replay(parent,case['job'],case['prefix'][:-1]);b=snapshot(e,f);a=case['prefix'][-1]
            f=step(s,f,a);n=snapshot(e,f);assert f.page=='GRID_UNVERIFIED' and f.action_gaps==(GAP,)
            files.write(p,dict(**case,parent=parent.interface_signature().state_sha256,before=b,after=n,card_ids=list(e._source._backend.CARD_IDS),relic_ids={str(n):k for k,n in __import__('silent_env.observation',fromlist=['schema']).schema()['enums']['RelicId'].items()}))
        c=files.read(p);b,n=c['before'],c['after'];op=case['prefix'][-1];role=c['transition']['before']['event']
        if b['page']=='BOSS_RELIC_PICKER':role=c['relic_ids'][str(int(b['choices'][op-110]['parameters'][0])-1)]
        if not role:role='MAP_EVENT_'+str(n['selection']['grid_task_enum'])
        item=dict(index=i,source=role,task=n['selection']['grid_task_enum'],count=len(n['choices']),belt=b['belt'],relics=b['relics'],hash=files.sha(p),floor=b['floor'])
        print(i,role,item['task'],item['count'],item['belt'],[x[0] for x in b['relics']],flush=True);summary.append(item)
    assert len(summary)==9;files.write(HERE/'ORIGINS.json',dict(parent=parent.interface_signature().state_sha256,reference=files.sha(COHORT/'AUDIT_367.json'),rows=summary))
if __name__=='__main__':run()
