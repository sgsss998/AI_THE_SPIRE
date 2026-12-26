"""Recover input pools before the original BossChest constructor or Calling Bell ever draw."""
from pathlib import Path
from functools import lru_cache
from tempfile import TemporaryDirectory
from ..registered_stage_calibration import edition as previous
from ...death_family.thief_rewards.observation.build import build
from ..registered_reward_population.survey import HERE as SOURCE
from ..following_combat.capture import replay,step,legal
from ..bowl_doll_followups import paired
from ...event_results.session import relics,deck
from ... import campaign
HERE=Path(__file__).resolve().parent
CASES=(2505,3515,4151)
@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return build(tmp,HERE/'pools.cpp','_r7_bell_shelves')
def record(i):
    data=campaign.read(SOURCE/'cases'/f'{i}.json');assert data['signature']==previous.interface_signature().state_sha256
    return data
def snap(e,f):
    v=f.state.vector;p=reader().read(e._source._env);ids=e._source._backend.CARD_IDS
    return dict(page=f.page,gaps=f.action_gaps,legal=legal(f),stats=v[:6],keys=v[12:15],held=[[paired.native_relic(k),count-1] for k,count in relics(v)],
                deck=[[ids[k-1],up] for k,up in deck(v)],belt=[paired.source.POTIONS.get(int(n),'Potion Slot') for n in v[17:17+int(v[16])]],
                pools={kind:[paired.native_relic(w) for w in p[kind]] for kind in ('boss','common','uncommon','rare')},
                rng=p['relic_rng'],offers=[list(map(int,e._raw.raw_base[k:k+6])) for k in range(322,706,6) if e._raw.raw_base[k]],
                physics=str(e._raw.packet_sha256))
def run(i):
    d=record(i);seq=d['inputs'];e,s,f=replay(previous,d['job'],seq[:-5]);rows=[]
    for j,a in enumerate(seq[-5:]):
        rows.append(dict(next=a,**snap(e,f)));f=step(s,f,a)
    rows.append(snap(e,f))
    assert rows[-2]['page']=='BOSS_RELIC_PICKER' and rows[-1]['page']=='REWARD_UNVERIFIED'
    prior=next((r for r in rows if r['stats'][3]==16 and r['next']==171),None)
    if prior is None:raise ValueError([(r['page'],r.get('next')) for r in rows])
    emitted=[paired.native_relic(r[1]) for r in rows[-2]['offers'][:3]]
    print('pool before/after',i,prior['pools']['boss'],rows[-2]['pools']['boss'],emitted,flush=True)
    src=dict(index=i,input=campaign.sha(SOURCE/'cases'/f'{i}.json'),job=d['job'],opening=prior,boss=rows[-2],after_bell=rows[-1],transitions=[(r['page'],r['stats'][:4],r.get('next')) for r in rows])
    campaign.write(HERE/f'INPUT_{i}.json',src)
    print(i,src['transitions'],[(k,prior['pools'][k][:3]) for k in ('boss','common','uncommon','rare')],flush=True)
if __name__=='__main__':
    for i in CASES:run(i)
