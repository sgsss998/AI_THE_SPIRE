"""Capture the original B77 first partial and replay its exact input on the current common candidate."""
import gzip,json
from pathlib import Path
from ..registered_rooms_and_boss_gifts import edition as parent
from ..registered_permanent_grids import capture as c
from ... import campaign as files
HERE=Path(__file__).resolve().parent
B77=HERE.parent/'registered_reward_and_selection'
GAP='event_outcome_page_unverified'

def cases():
    path,=(B77/'cohort').rglob('RESULT_0_of_1.json')
    assert files.sha(path)==files.read(B77/'AUDIT_367.json')['report_sha256']
    output=[]
    for rec in files.read(path)['rows']:
        if not rec['first'] or rec['first'][1]!='first_partial':continue
        i=rec['index'];route=path.parent/'routes'/f'{i:04d}.json.gz'
        assert files.sha(route)==rec['record']
        d=json.loads(gzip.decompress(route.read_bytes()));row=d['row'];point=row['first_partial'];before=point['before']
        if point['after']['gaps']!=[GAP] or before['event'] not in ('BIG_FISH','WORLD_OF_GOOP'):continue
        n=point['step'];output.append(dict(index=i,job=d['identity']['job'],prefix=row['actions'][:n],source=rec['record'],step=n,event=before['event']))
    assert len(output)==10
    return output

def inspect(case):
    i=case['index'];p=HERE/f'CASE_{i}.json'
    if p.is_file():return
    e,s,f=c.replay(parent,case['job'],case['prefix'][:-1]);before=c.snapshot(e,f);f=c.step(s,f,case['prefix'][-1]);after=c.snapshot(e,f)
    files.write(p,dict(**case,before=before,after=after,parent=parent.interface_signature().state_sha256))
    print(i,case['event'],before['belt'],before['relics'],after['relics'][-1],before['resources'][:3],after['resources'][:3],after['gaps'],flush=True)
if __name__=='__main__':
    for case in cases():inspect(case)
