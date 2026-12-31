"""Capture the closed chest, actual RNG positions and reward pools before the original open action."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
from ..registered_family_candidate import edition,campaign
from ..registered_family_reward_origins import survey
from ..bowl_doll_followups.source import deck,relics,REL,POTIONS,relic_class
from ..following_combat.capture import replay,step
from ...death_family.thief_rewards.observation.build import build
from ...opening_edges.shrine.session import observer
from ...deep_events.wheel_relics.session import words
from experiments.common_relic193.pools import core_pools

HERE=Path(__file__).resolve().parent
CASES=(3916,3934,5887,7054,9102,9438,9901)
files=campaign.files

@lru_cache
def chest():
    with TemporaryDirectory() as folder:
        return build(folder,HERE/'chest.cpp','_r7_closed_cursed_chest')

def trial(i):
    path=survey.HERE/'cases'/f'{i}.json'
    case=files.read(path)
    audit=files.read(campaign.HERE/'AUDIT_367.json')
    route=campaign.HERE/'cohort'/audit['signature']/audit['runner']/'routes'/f'{i:04}.json.gz'
    assert files.sha(route)==case['route']
    with gzip.open(route,'rt') as stream:row=json.load(stream)
    actions=row['row']['actions']
    assert actions[-1]==case['action']==110 and case['job']==row['identity']['job']
    e,s,f=replay(edition,case['job'],actions[:-1])
    env=e._source._env;v=e._raw.raw_base;names=e._source._backend.CARD_IDS
    assert e._raw.packet_sha256==case['source']
    n=observer().audit(env)
    lookup,_=core_pools()
    size,tier,gold=chest().read(env)
    def state(raw):
        return dict(stats=list(map(int,raw[:6])),keys=[bool(x) for x in raw[12:15]],
                    deck=[[names[c-1],u] for c,u in deck(raw)],held=[[("Boot" if REL[k]=="THE_BOOT" else relic_class(REL[k])),n] for k,n in relics(raw)],
                    belt=[POTIONS.get(k) if k else None for k in raw[17:17+int(raw[16])]])
    data=dict(index=i,seed=str(case['job']['seed']),job=case['job'],route_sha256=case['route'],
              case_sha256=files.sha(path),inputs=actions,source=case['source'],layout=[size,tier,gold],
              pools={tier:[lookup[REL[r]] for r in n[tier]] for tier in ('common','uncommon','rare')},
              rng={key:list(words(n['all_rng'][idx])) for key,idx in [('card',2),('misc',6),('relic',11),('treasure',13)]},
              before=state(v))
    f=step(s,f,actions[-1]);assert e._raw.packet_sha256==case['after_source']
    data.update(after=state(e._raw.raw_base),sim_offers=case['physical'])
    files.write(HERE/f'INPUT_{i}.json',data)
    print(i,size,tier,gold,data['before']['held'],data['after']['deck'][-1],flush=True)
if __name__=='__main__':
    for i in CASES:trial(i)
