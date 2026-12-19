"""Collect every unresolved reward in the signed cohort with the actual objects, purse, belt and menu."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import json
from ... import campaign,returned_shop_and_card_identity as edition
from ..v77 import campaign as runner
from ..v77.failures import capture as physical
from ..v78.recheck import OUTPUT as SOURCE
from ..following_combat.capture import replay,step
from ...wall.verify import legal
from ...episode import fingerprint
HERE = Path(__file__).resolve().parent

def one(idx):
    original=campaign.read(SOURCE/f'{idx}.json')
    job=original['job']
    before=original['after']
    path=HERE/'cases'/f'{idx}.json'
    if path.exists():
        data=campaign.read(path)
        assert data['job']==job and data['source_trace']==before['trace']
        return data
    _,encoded=runner.worker(job,edition.__name__,2000)
    row=json.loads(encoded)
    finding=row['first_partial']
    assert row['trace_sha256']==before['trace'] and row['determinism']['matched'] and finding==before['first_partial']
    count=finding['step']
    assert 0<count<=len(row['actions'])
    actions=row['actions'][:count]
    e,s,f=replay(edition,job,actions[:-1])
    assert fingerprint(f).hex()==finding['before']['sha256']
    initial=physical(e._raw); page=f.page
    f=step(s,f,actions[-1])
    assert fingerprint(f).hex()==finding['after']['sha256'] and f.action_gaps
    view=e._inner.delegate._reward;raw=e._raw
    fields=physical(raw)
    buttons=[list(f.state.vector[j:j+6]) for j in range(322,706,6) if f.state.vector[j]]
    data=dict(index=idx,job=job,signature=edition.interface_signature().state_sha256,source_trace=before['trace'],
              actions=actions,source_status=before['reason'],previous_scene=finding['before']['scene'],
              original_problem=finding,previous_page=page,page=f.page,before=initial,after=fields,
              owner=type(view).__module__+'.'+type(view).__qualname__ if view is not None else None,
              public_actions=legal(f),public_rewards=buttons,
              underlying=[dict(slot=c['slot'],kind=c['kind_name'],legal=c['legal'],attributes=list(c['parameters']))
                          for c in raw.choice_metadata['choices']],
              original_rights=[i for i,bit in enumerate(raw.backend_mask) if bit])
    campaign.write(path,data)
    return data

def run(workers):
    prior=campaign.read(SOURCE/'RESULT.json')
    ids=[]
    for i in prior['remaining']:
        case=campaign.read(SOURCE/f'{i}.json')['after']
        f=case['first_partial']
        if f and 'REWARD' in f['after']['page']:ids.append(i)
    (HERE/'cases').mkdir(exist_ok=True)
    with ProcessPoolExecutor(workers) as pool:rows=list(pool.map(one,ids))
    groups=defaultdict(list)
    for row in rows:
        kinds=tuple(c['kind'] for c in row['underlying'])
        key=(row['previous_scene'], row['owner'], kinds,tuple(p for p in row['after']['belt'] if p))
        groups[key].append(row['index'])
    report=dict(source=campaign.sha(SOURCE/'RESULT.json'),cases=len(rows),indices=ids,groups=[dict(prior_scene=k[0],controller=k[1],
                native_items=k[2],potions=k[3],count=len(v),ids=v) for k,v in sorted(groups.items(),key=lambda item:-len(item[1]))])
    campaign.write(HERE/'GROUPS.json',report)
    print(len(ids),len(groups),flush=True)
if __name__=='__main__':
    import sys
    run(int(sys.argv[1]) if len(sys.argv)>1 else 2)
