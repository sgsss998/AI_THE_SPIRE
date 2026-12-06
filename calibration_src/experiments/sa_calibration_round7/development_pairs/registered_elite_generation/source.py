"""Recover inputs to elite victory rewards from the current inventory-controls routes."""
import gzip
import json
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_inventory_controls import edition
from ..registered_family_reward_origins import survey
from ..registered_cursed_chests import capture as chest
from ..registered_hexaghost_reward import source as boss
from ..registered_looter_bowl import capture as loot

HERE = Path(__file__).resolve().parent
files = chest.files
OLD = HERE.parent / 'registered_inventory_controls'
STAR = 'BLACK_STAR'

@lru_cache
def reader():
    with TemporaryDirectory() as temp:
        return boss.build(temp, boss.HERE / 'streams.cpp', '_r7_live_boss_loot_streams')

@lru_cache
def mapping():
    with TemporaryDirectory() as temp:
        return boss.build(temp,HERE/"map.cpp","_r7_elite_reward_map")

def capture(index):
    audit = files.read(OLD / 'AUDIT_367.json')
    path = OLD / 'cohort' / audit['signature'] / audit['runner']
    entry = next(row for row in files.read(path/'RESULT_0_of_1.json')['rows'] if row['index']==index)
    route = path/'routes'/f'{index:04}.json.gz'
    assert files.sha(route) == entry['record']
    old = json.loads(gzip.decompress(route.read_bytes()))
    job, moves = old['identity']['job'], old['row']['actions']
    e, session, before = loot.replay(edition,job,moves[:-1])
    assert before.page == 'DELEGATED' and e._raw.raw_base[5:10] == (20,9,1,4,0)
    case = files.read(survey.HERE/'cases'/f'{index:04}.json')
    assert e._raw.packet_sha256 == case['source']
    env=e._source._env
    pre=chest.observer().audit(env)
    spot=mapping().position(env)
    streams=reader().read(env,True)
    streams['relic']=chest.words(pre['all_rng'][11])
    names=e._source._backend.CARD_IDS
    lookup=chest.core_pools()[0]
    def state(v):
        return dict(stats=list(v[:26]),deck=[[names[k-1],u] for k,u in chest.deck(v)],
                    held=[[('Boot' if chest.REL[k]=='THE_BOOT' else chest.relic_class(chest.REL[k])),n] for k,n in chest.relics(v)],
                    belt=[chest.POTIONS.get(k) for k in v[17:17+int(v[16])]])
    data=dict(job=job,inputs=moves,old_route_sha256=entry['record'],old_signature=audit['signature'],
              before=state(e._raw.raw_base),streams=streams,
              pools={t:[lookup[chest.REL[r]] for r in pre[t]] for t in ('common','uncommon','rare')},
              old_input=case['source'],enemies=[m['id'] for m in case['enemies']])
    next_frame=loot.step(session,before,moves[-1])
    assert next_frame.page=='REWARD_UNVERIFIED' and e._raw.packet_sha256==case['after_source']
    post=chest.observer().audit(env);post_rng=reader().read(env,False);post_rng['relic']=chest.words(post['all_rng'][11])
    raw=e._raw.raw_base
    data.update(after=state(raw),physical=case['physical'],post_streams=post_rng,
                cards=[[names[int(r['parameters'][0])-1],int(r['parameters'][1])] for r in case['physical'] if r['kind']=='CARD'],
                drops=[lookup[chest.REL[int(r['parameters'][0])]] for r in case['physical'] if r['kind']=='RELIC'],
                map_position=spot, burning=spot[:2]==spot[2:])
    assert (data['burning'] and not bool(raw[13]))==any(r['kind']=='KEY' for r in case['physical'])
    files.write(HERE/f'INPUT_{index}.json',data)
    print(index,data['enemies'],data['drops'],flush=True)

if __name__=='__main__':
    import sys
    for index in map(int,sys.argv[1:]):capture(index)
