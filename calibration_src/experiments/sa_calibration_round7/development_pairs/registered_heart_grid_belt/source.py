"""Extract the continuous retail cycle around the exact Heart route's floor-25 campfire."""
import gzip,json
from pathlib import Path
from ..registered_gym_reward_coverage import survey
from ..natural_act_four import arena
from ... import campaign

HERE=Path(__file__).resolve().parent
ARCHIVE=arena.HERE/'original-inputs-991784430-uninterrupted.jsonl.raw.gz'
def extract():
    baseline=campaign.read(survey.HERE/'SURVEY.json')
    assert campaign.sha(ARCHIVE)==baseline['retail_archive_sha256']
    plan=campaign.read(arena.HERE/'ACT4_FURTHEST.json')
    rows={}
    with gzip.open(ARCHIVE,'rt') as f:
        for r in map(json.loads,f):
            i=r['step']
            if 328<=i<=331:rows[i]=r['source']
    assert set(rows)==set(range(328,332))
    assert [rows[i]['game_state']['screen_type'] for i in range(328,332)]==['REST','GRID','GRID','REST']
    before=rows[328]['game_state'];grid=rows[329]['game_state'];post=rows[331]['game_state']
    deck=before['deck'];lookup={c['uuid']:i for i,c in enumerate(deck)}
    candidates=[lookup[c['uuid']] for c in grid['screen_state']['cards']]
    assert len(candidates)==20 and len(set(candidates))==20
    assert [c['uuid'] for c in deck]==[c['uuid'] for c in post['deck']]
    delta=[i for i,(x,y) in enumerate(zip(deck,post['deck'])) if x['upgrades']!=y['upgrades']]
    assert delta==[candidates[13]] and deck[delta[0]]['id']=='Catalyst' and grid['potions'][0]['id']=='PowerPotion'
    record=dict(seed=plan['seed'],route=campaign.sha(arena.HERE/'ACT4_FURTHEST.json'),start=328,prefix=plan['actions'][:328],
        source_archive=campaign.sha(ARCHIVE),source_survey=campaign.sha(survey.HERE/'SURVEY.json'),snapshot={str(k):v for k,v in rows.items()},
        operations=plan['actions'][328:331],physical=candidates,upgraded=delta[0],registered=baseline['missing_boundaries'][-1])
    output=HERE/'ORIGINAL_ROUTE.json.gz';output.write_bytes(gzip.compress(json.dumps(record,separators=(',',':')).encode(),mtime=0))
    return record

def read():
    return json.loads(gzip.decompress((HERE/'ORIGINAL_ROUTE.json.gz').read_bytes()))
if __name__=='__main__':
    z=extract();print(z['operations'],z['upgraded'])
