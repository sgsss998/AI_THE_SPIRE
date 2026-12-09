"""Retain actual pre-kill loot streams and the gold the living Looter was still holding."""
from pathlib import Path
from tempfile import TemporaryDirectory
from functools import lru_cache
from ...death_family.thief_rewards.observation.build import build,observer
from ...development_rewards.encounters.session import enemy_receipt
from ..registered_reward_population import survey
from ..bowl_doll_followups.source import relics,REL,POTIONS,deck,relic_class
from ..following_combat.capture import replay,step
from ..registered_stage_calibration import edition
from ... import campaign
HERE=Path(__file__).resolve().parent
@lru_cache
def stream():
    with TemporaryDirectory() as t:return build(t,HERE/'capture.cpp','_r7_bowl_looter_streams')
def rng(e):
    d=stream().read(e._source._env)
    for k in ('treasure','potion','card'):d[k]=[int(v)%(1<<64) if i<2 else v for i,v in enumerate(d[k])]
    return d
def run(i):
    file=survey.HERE/'cases'/f'{i}.json'
    case=campaign.read(file);actions=case['inputs'];job=case['job']
    e,s,f=replay(edition,job,actions[:-1]);v=f.state.vector;ids=[int(v[j]) for j in range(993,1253,52)]
    native=observer().values(e._source._env,f.engine_steps,ids)
    before=rng(e)
    f=step(s,f,actions[-1]);w=e._raw.raw_base;actors=enemy_receipt(e._source._env,f.engine_steps)
    assert [m['id'] for m in actors]==['LOOTER'] and actors[0]['hp']==0 and not actors[0]['escaping']
    assert native[0]==case['physical'][0]['parameters'][0] and all(v==0 for v in native[1:])
    assert e._raw.packet_sha256==case['packet']
    names=e._source._backend.CARD_IDS
    data=dict(job=job,source=campaign.sha(file),signature=edition.interface_signature().state_sha256,inputs=actions,
        purse=native[0],streams=before,after_streams=rng(e),actors=actors,stats=list(w[:26]),physical=case['physical'],
        deck=[[names[k-1],u] for k,u in deck(w)],held=[[relic_class(REL[k]),n] for k,n in relics(w)],
        belt=[POTIONS.get(k) for k in w[17:17+int(w[16])]],cards=[[names[row[1]-1],row[2]] for row in case['rewards'] if row[0]==1])
    campaign.write(HERE/f'INPUT_{i}.json',data)
    print(i,native,before,data['cards'],flush=True)
if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else (1096,2499,3588):run(i)
