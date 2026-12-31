"""Locate all singly attributed original grid / smith inventory first differences and recheck current public masks."""
from concurrent.futures import ProcessPoolExecutor
import gzip,json
from pathlib import Path
from ..registered_selection_controls import source as old
from ..registered_reward_and_selection import edition as parent
HERE=Path(__file__).resolve().parent
files=old.files
GAPS={'remaining_grid_inventory_actions_unverified','occupied_smith_inventory_controls_not_exhaustively_checked'}
def cases():
    path,=(HERE.parent/'registered_inventory_controls'/'cohort').rglob('RESULT_0_of_1.json');audit=files.read(HERE.parent/'registered_inventory_controls'/'AUDIT_367.json')
    assert files.sha(path)==audit['report_sha256'];out=[]
    for record in files.read(path)['rows']:
        if not record['first'] or record['first'][1]!='first_partial':continue
        i=record['index'];route=path.parent/'routes'/f'{i:04d}.json.gz';assert files.sha(route)==record['record']
        r=json.loads(gzip.decompress(route.read_bytes()));first=r['row']['first_partial'];gap=first['after']['gaps']
        if len(gap)!=1 or gap[0] not in GAPS:continue
        out.append(dict(index=i,job=r['identity']['job'],route=record['record'],prefix=r['row']['actions'][:first['step']],step=first['step'],before=first['before'],after=first['after']))
    assert len(out)==17;return out
from ..v77.failures import capture as noncombat
def snapshot(e,f):return old.snapshot(e,f) if f.state.vector[7] else noncombat(e._raw)
def inspect(c):
    if (HERE/f'CASE_{c["index"]}.json').is_file():return
    e,s,f=old.hand.replay(parent,c['job'],c['prefix'][:-1]);prior=snapshot(e,f);f=old.hand.step(s,f,c['prefix'][-1]);v=f.state.vector
    raw=e._raw;fields=['task_name','combat_select_active','input_state'];selection=raw.choice_metadata.get('selection') or {};data=dict(c,signature=parent.interface_signature().state_sha256,
        actual_page=f.page,current_gaps=f.action_gaps,inventory=[old.POTIONS.get(i) for i in v[17:22]],legal=old.hand.legal(f),selection={k:selection.get(k) for k in fields},
        snapshot_before=prior,snapshot=snapshot(e,f));p=HERE/f'CASE_{c["index"]}.json';files.write(p,data);print(c['index'],data['actual_page'],data['current_gaps'],data['inventory'],data['selection']['task_name'],flush=True)
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=2) as pool:list(pool.map(inspect,cases()))
