"""Locate each genuine first inventory difference in the signed 367 jobs, then restore its own process."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip,json
from ..registered_hand_bottle_rules import source as hand
from ..registered_inventory_controls import edition as parent
from ..registered_three_shapes.source import snapshot
from ..elite_modifiers.paired_orders import POTIONS

HERE=Path(__file__).resolve().parent
files=hand.campaign
GAP='combat_selection_inventory_unverified'
def listed():
    path,=(HERE.parent/'registered_inventory_controls'/'cohort').rglob('RESULT_0_of_1.json')
    audit=files.read(HERE.parent/'registered_inventory_controls'/'AUDIT_367.json')
    result=files.read(path)
    assert files.sha(path)==audit['report_sha256'] and result['signature']==parent.interface_signature().state_sha256
    cases={}
    for row in result['rows']:
        if not row['first'] or row['first'][1]!='first_partial':continue
        index=row['index'];route=path.parent/'routes'/f'{index:04d}.json.gz'
        assert files.sha(route)==row['record']
        full=json.loads(gzip.decompress(route.read_bytes()));m=full['row']['first_partial']
        if m['after']['gaps']!=[GAP]:continue
        assert m['step']==row['first'][0] and full['identity']['job']['index']==index
        cases[index]=dict(index=index,job=full['identity']['job'],step=m['step'],report=files.sha(path),source_route=row['record'],
                          route=str(route.relative_to(HERE.parent)),prefix=full['row']['actions'][:m['step']],expected=m['after'])
    assert len(result['rows'])==367 and len(cases)==32
    return cases
def run(c):
    e,s,f=hand.replay(parent,c['job'],c['prefix'][:-1]);before=snapshot(e,f);a=c['prefix'][-1];g=hand.step(s,f,a)
    assert list(g.action_gaps)==[GAP] and hand.legal(g)==c['expected']['legal'] and g.page==c['expected']['page']
    after=snapshot(e,g);task=e._raw.choice_metadata['selection']['task_name']
    rows=e._raw.choice_metadata['choices']
    c=dict(c,before=before,after=after,action=a,menu=dict(task=task,floor=int(g.state.vector[3]),page=g.page,
        belt=[POTIONS.get(k) for k in g.state.vector[17:19]],relics=[r[0] for r in after['relics']],
        legal=hand.legal(g),physical_choices=[dict(r['card_identity']) if r.get('card_identity') else None for r in rows],gaps=g.action_gaps))
    files.write(HERE/f'CASE_{c["index"]}.json',c)
    print(c['index'],task,c['menu']['belt'],flush=True)
if __name__=='__main__':
    cases=listed()
    with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(run,cases.values()))
