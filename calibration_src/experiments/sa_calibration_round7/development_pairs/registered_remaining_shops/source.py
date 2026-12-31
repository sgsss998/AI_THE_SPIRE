"""Locate the exact first remaining shop gap on each signed 343 trajectory and preserve the pre-entry generators."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import gzip
import json
from ..registered_combat_and_merchant_gifts import edition,run
from ..registered_shop_frontiers import positions,source

HERE=Path(__file__).resolve().parent

def cases():
    audit=source.files.read(run.HERE/'AUDIT_367.json')
    assert audit['signature']==edition.interface_signature().state_sha256
    root=run.HERE/'cohort'/audit['signature']/audit['runner']
    report=root/'RESULT_0_of_1.json'
    assert source.files.sha(report)==audit['report_sha256']
    for item in source.files.read(report)['rows']:
        if not item['flags']:continue
        path=root/'routes'/f"{item['index']:04}.json.gz"
        assert source.files.sha(path)==item['record']
        with gzip.open(path,'rt') as stream:
            data=json.load(stream)
        problem=data['row']['first_partial']
        if problem and source.GAP in problem['after']['gaps']:
            assert not problem['after']['complete'] and problem['before']['complete']
            yield item['index'],data['identity']['job'],data['row']['actions'][:problem['step']],problem,item['record']

def one(task):
    index,job,actions,first,record=task
    e,ss,f=source.replay(edition,job,[])
    floor=first['after']['floor']
    entry=shelf=None
    for j,a in enumerate(actions):
        approach=None
        if f.state.vector[6]==5 and f.state.vector[3] in (floor-1,floor):
            approach=dict(step=j,window=source.store.observe(e,f),physical=positions.snapshot(e._source._env))
        f=source.step(ss,f,a)
        if approach and f.page=='SHOP_ROOM' and f.state.vector[3]==floor:
            entry=dict(entry_action=a,before=approach,after=dict(window=source.store.observe(e,f),physical=positions.snapshot(e._source._env)))
        if entry and shelf is None and f.page=='SHOP_SCREEN':
            shelf=source.store.observe(e,f)
    assert entry is not None and shelf is not None and f.page==first['after']['page'] and list(f.action_gaps)==first['after']['gaps']
    observed=source.store.observe(e,f)
    assert observed['mask']==first['after']['legal'] and f.engine_steps==first['after']['engine_steps']
    data=dict(index=index,job=job,route=record,interface=edition.interface_signature().state_sha256,
              entry=entry,shelf=shelf,prefix=actions,first=first,after=observed,
              commands={str(a):str(e._inner._commands.get(a)) for a in observed['mask']})
    source.files.write(HERE/f'POSITION_{index:04}.json',data)
    omitted=[x['name'] for x in observed['offers'] if x['enabled'] and not x['visible']]
    print(index,f.page,omitted,observed['belt'],flush=True)

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:list(pool.map(one,cases()))
