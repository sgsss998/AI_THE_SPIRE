"""Capture the event purse before combat and the independent drop streams before the lethal input."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json
from ..registered_family_candidate import campaign,edition
from ..registered_family_reward_origins import survey
from ..following_combat.capture import replay,step
from ..mushroom_statue_loot import source as former
from ..registered_enemy_exits import original as inventory

HERE=Path(__file__).resolve().parent
files=campaign.files
def indices():
    groups=files.read(survey.HERE/'SURVEY.json')['groups']
    return sorted(i for group in groups if group['room']==[9,1,3,0] and group['enemies']==['FUNGI_BEAST']*3 for i in group['indices'])

@lru_cache
def observer():
    with TemporaryDirectory() as t:return former.build(t,former.HERE/'inspector.cpp','_r7_fungi_source')
def state(env):
    data=observer().state(env)
    for k in ('misc','card','potion'):data[k]=[int(x)%(2**64) if i<2 else int(x) for i,x in enumerate(data[k])]
    return data

def run(idx):
    assert idx in indices()
    file=survey.HERE/'cases'/f'{idx:04}.json';case=files.read(file)
    history=next(campaign.HERE.glob(f'cohort/*/*/routes/{idx:04}.json.gz'))
    assert files.sha(history)==case['route']
    row=json.load(gzip.open(history))['row'];floor=case['after']['room'][0]
    e,s,f=replay(edition,case['job'],[]);event=[];last=None
    for i,a in enumerate(row['actions']):
        v=f.state.vector
        if v[3]==floor and (v[9]==former.EVENT or 'MUSHROOM' in f.page):
            event.append(dict(index=i,page=f.page,action=a,streams=state(e._source._env)))
        if i+1==len(row['actions']):
            assert v[6:9]==(9,1,3)
            last=state(e._source._env)
        f=step(s,f,a)
    assert event and last and f.page=='REWARD_UNVERIFIED' and e._raw.packet_sha256==case['after_source']
    v=f.state.vector;names=e._source._backend.CARD_IDS
    deck=[[names[int(i)-1],int(up)] for i,up in former.game.deck(v)]
    relics=[[inventory.paired.native_relic(k),int(n)-1] for k,n in former.game.relics(v)]
    potions=[inventory.paired.source.POTIONS.get(int(w)) for w in v[17:17+int(v[16])]]
    assert not any(potions)
    doc=dict(index=idx,job=case['job'],cohort_version=edition.interface_signature().state_sha256,registration=files.sha(file),route=case['route'],prefix=row['actions'],
             event=event,reward_before=last,reward_after=state(e._source._env),deck=deck,stats=list(v[:32]),relics=relics,belt=potions,packet=e._raw.packet_sha256,
             choices=[dict(kind=c['kind_name'],parameters=c['parameters'],name=(c.get('card_identity') or {}).get('native_id'),legal=c['legal']) for c in e._raw.choice_metadata['choices']])
    files.write(HERE/f'SOURCE_{idx}.json',doc);print(idx,floor,[(z['page'],z['action']) for z in event],flush=True)

if __name__=='__main__':
    import sys
    for i in list(map(int,sys.argv[1:])) or indices():run(i)
