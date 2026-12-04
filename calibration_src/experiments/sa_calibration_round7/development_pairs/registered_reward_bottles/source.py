"""Resolve the reward handler and physical reward items at each registered inventory gap."""
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ..registered_unified_candidate import campaign,edition
from ..registered_looter_bowl import capture as loot
from ..following_combat.capture import replay,legal
from ..campfire_inventory.original import retail_relic

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/'registered_unified_candidate'
INDEX=OLD/'FIRST_BOUNDARIES.json'

def native_class(name):
    aliases={'THE_BOOT':'Boot','PAPER_KRANE':'PaperCrane'}
    return aliases[name] if name in aliases else retail_relic(name)

def capture(i):
    sig=edition.interface_signature().state_sha256
    snap=campaign.files.read(OLD/'first_boundaries'/sig/f'{i:04}.json')
    folder=next((OLD/'cohort'/sig).glob('*/RESULT_0_of_1.json')).parent
    path=folder/'routes'/f'{i:04}.json.gz'
    if campaign.files.sha(path)!=snap['route']:
        raise ValueError(f'Unexpected source run at {i}')
    with gzip.open(path,'rt') as stream:
        route=json.load(stream)
    job=snap['job']
    source=route['row']['actions'][:snap['step']]
    e,session,frame=replay(edition,job,source)
    h=e._inner.delegate._reward
    raw=e._raw
    v=raw.raw_base
    if raw.packet_sha256!=snap['after']['packet'] or legal(frame)!=snap['after']['legal']:
        raise ValueError(f'Unmatched reward state at {i}')
    rows=[list(v[j:j+6]) for j in range(322,706,6) if v[j]]
    names=e._source._backend.CARD_IDS
    cfg=dict(seed=str(job['seed']),stats=list(v[:26]),belt=snap['after']['belt'],
             held=[[native_class(loot.REL[r]),n] for r,n in loot.relics(v)],
             deck=[[names[k-1],u] for k,u in loot.deck(v)],streams=loot.rng(e),
             physical=rows,cards=[[names[int(r[1])-1],int(r[2]),int(r[3])] for r in rows if r[0]==1])
    if len(cfg['held'])!=v[23] or len(cfg['deck'])!=v[22]:
        raise ValueError('Failed to recover all deck or relic instances')
    note=dict(index=i,step=snap['step'],sig=sig,route=snap['route'],raw=raw.packet_sha256,job=job,
              owner=type(h).__module__+'.'+type(h).__name__,pages=[c.__name__ for c in type(h).__mro__],
              cfg=cfg, legal=legal(frame),choices=getattr(h,'choices',None),outside=list(v[17:22]),
              open_bundle=getattr(h,'bundle',None),view=frame.page)
    campaign.files.write(HERE/'cases'/f'{i:04}.json',note)
    return dict(index=i,owner=note['owner'],belt=cfg['belt'],rows=len(rows),step=snap['step'])

def run():
    manifest=campaign.files.read(INDEX)
    ids=[row['index'] for row in manifest['index'] if 'inventory_or_claim_actions_unverified' in row['gaps']]
    (HERE/'cases').mkdir(exist_ok=True)
    with ProcessPoolExecutor(3) as pool: rows=list(pool.map(capture,ids))
    campaign.files.write(HERE/'CASES.json',dict(source=campaign.files.sha(INDEX),rows=rows))
    print(len(rows),flush=True)

if __name__=='__main__':
    run()
