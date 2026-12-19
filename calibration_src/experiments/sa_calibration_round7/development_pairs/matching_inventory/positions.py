"""Retain the physical board and all decision-relevant assets for all unresolved matching-event entries."""
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ... import returned_shop_and_card_identity as edition, campaign
from ..v77 import campaign as runner
from ..v78.retained import HERE as prior
from ..following_combat.capture import replay,step
from ...match_board.observation import faces
from ...late_shops.courier.supplies.session import reader
from ...event_results.session import deck,relics
from ...shop_range.audit import POT,REL
from ...wall.verify import legal
HERE=Path(__file__).resolve().parent
SOURCE=prior/'previously_flagged'
GAP='unresolved_choice_boundary:Env.matchSeen.public_grid'

def capture(index):
    ref=campaign.read(SOURCE/f'{index}.json')
    old=ref['after'];job=ref['job']
    dest=HERE/f'CASE_{index}.json'
    if dest.exists():
        cached=campaign.read(dest)
        if cached['trace']!=old['trace'] or cached['job']!=job:raise ValueError('Case identity mismatch')
        return cached
    _,text=runner.worker(job,edition.__name__,2000)
    row=json.loads(text)
    assert old['trace']==row['trace_sha256'] and row['determinism']['matched']
    bound=old['first_partial']['step']
    prefix=row['actions'][:bound]
    e,s,f=replay(edition,job,prefix[:-1])
    if f.state.vector[6]!=5:raise ValueError((index,f.page,f.state.vector[3:10]))
    rng=reader().snapshot(e._source._env)['card']
    f=step(s,f,prefix[-1])
    assert GAP in f.action_gaps
    layout=faces(e,f);v=f.state.vector;ids=e._source._backend.CARD_IDS
    collect=dict(index=index,job=job,trace=old['trace'],prefix=prefix,version=edition.interface_signature().state_sha256,
                 seed=job['seed'],floor=int(v[3]),act=int(v[4]),hp=list(v[:3]),legal=legal(f),gaps=list(f.action_gaps),
                 card_rng=[rng[1],rng[2],rng[0]],relics=[[REL[k],count] for k,count in relics(v)],
                 belt=[POT[k] if k else None for k in v[17:17+int(v[16])]],keys=v[12:15],
                 deck=[[ids[k-1],up] for k,up in deck(v)],layout=[[ids[int(k)-1],int(up)] for k,up in zip(layout[::2],layout[1::2])])
    counts=Counter(tuple(tile) for tile in collect['layout'])
    assert len(collect['layout'])==12 and all(count%2==0 for count in counts.values())
    campaign.write(dest,collect)
    print(index,collect['floor'],[r for r,_ in collect['relics']],collect['belt'],flush=True)
    return collect
def run():
    old=campaign.read(SOURCE/'RESULT.json')
    jobs=[]
    for idx in old['remaining']:
        case=campaign.read(SOURCE/f'{idx}.json')['after']
        if GAP in ((case.get('first_partial') or {}).get('after') or {}).get('gaps',[]):jobs.append(idx)
    with ProcessPoolExecutor(2) as pool:cases=list(pool.map(capture,jobs))
    campaign.write(HERE/'POSITIONS.json',dict(source=campaign.sha(SOURCE/'RESULT.json'),size=len(cases),indices=jobs,
        party_counts=dict(Counter(' / '.join(sorted(r for r,_ in c['relics'])) for c in cases)),
        belt_counts=dict(Counter(' / '.join(x or 'empty' for x in c['belt']) for c in cases))))
if __name__=='__main__':run()
