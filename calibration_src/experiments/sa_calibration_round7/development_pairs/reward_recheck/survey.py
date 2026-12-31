"""Recover the registered physical and published choices for the outstanding historical rewards."""
from pathlib import Path
import gzip
import json

from ... import campaign, courier_process_sales as base
from ...event_results.session import relics
from ...shop_range.audit import POT, REL
from ...wall.verify import legal, step
from ...reward_family.belt_survey import permissions

HERE=Path(__file__).resolve().parent


def games():
    folder=campaign.HERE/'regression'/base.interface_signature().state_sha256
    jobs=campaign.read(folder/'process-manifest.json')['jobs']
    with gzip.open(folder/'games.jsonl.gz','rt') as src:
        for j,line in zip(jobs,src,strict=True):
            row=json.loads(line)
            if row['incomplete_action_sets']:
                yield j,row
    folder=campaign.RUNS/'discovery-courier-200-v70'
    jobs=campaign.read(folder/'manifest.json')['jobs']
    by_seed={j['seed']:j['process_rng'] for j in jobs}
    for path in sorted(folder.glob('shard-*.jsonl.gz')):
        with gzip.open(path,'rt') as src:
            for line in src:
                r=json.loads(line)
                if not r['incomplete_action_sets']:continue
                yield by_seed[r['seed']],r


def session(job, seed, edition=base):
    engine=edition.make_engine(process_words=job['initial_words'],purchase_sound=job['shop_pitch'])
    public=edition.make_session(engine)
    return engine,public,public.reset(seed)


def observe(engine,frame):
    v=frame.state.vector
    physical=engine._raw
    owner=engine._inner.delegate._reward
    holders=[]
    visited=set()
    while owner is not None and id(owner) not in visited:
        visited.add(id(owner)); holders.append(type(owner).__module__+'.'+type(owner).__qualname__)
        owner=vars(owner).get('reward', vars(owner).get('delegate'))
    rewards=frame.page in ('COMBAT_REWARD','CARD_REWARD')
    remove=getattr(engine,'_removal',None)
    return dict(page=frame.page,legal=legal(frame),gaps=frame.action_gaps,room=v[3:10],
        expected=sorted(permissions(frame)) if rewards and permissions(frame) is not None else None,
        holders=holders,removal_kind=getattr(remove,'kind',None),
        belt=[POT.get(int(w)) for w in v[17:17+int(v[16])]],relics=[[REL.get(int(k)),n] for k,n in relics(v)],
        offers=[list(v[k:k+6]) for k in range(322,706,6) if v[k]],
        raw_offers=[list(physical.raw_base[k:k+6]) for k in range(322,706,6) if physical.raw_base[k]],
        bindings=[[b.policy_id,b.simulator_id,b.operation] for b in physical.bindings])


def run():
    findings=[]
    for job,row in games():
        seed=row['seed']
        engine,public,frame=session(job,seed)
        for index,act in enumerate(row['actions']):
            if frame.action_gaps and frame.page in ('CARD_REWARD','COMBAT_REWARD','REMOVE_GRID','REMOVE_LEAVE','REMOVE_CONFIRM','LIQUID_MEMORIES_DISCARD'):
                observed=observe(engine,frame)
                findings.append(dict(seed=seed,index=index,process=job,actions=row['actions'][:index],observed=observed))
                print(seed,index,frame.page,observed['holders'][:2],observed['belt'],observed['removal_kind'],flush=True)
            frame=step(public,frame,act)
    campaign.write(HERE/'ROUTES.json',findings)


if __name__=='__main__':
    run()
