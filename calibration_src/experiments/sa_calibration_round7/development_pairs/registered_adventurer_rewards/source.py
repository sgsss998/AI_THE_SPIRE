"""Capture the actual Dead Adventurer search that starts each of the eight registered fights."""
import gzip,json
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_elite_generation import source as elite
from ..registered_looter_bowl import capture as loot
from ..registered_cursed_chests import capture as chest
from ..registered_family_reward_origins import survey

HERE=Path(__file__).resolve().parent
CASES=(1750,1998,2618,4236,5619,5976,6199,9260)
files=elite.files

@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return elite.boss.build(tmp,HERE/'observe.cpp','_r7_dead_adventurer_phase')

def capture(i):
    a=files.read(elite.OLD/'AUDIT_367.json');base=elite.OLD/'cohort'/a['signature']/a['runner']
    record=next(v for v in files.read(base/'RESULT_0_of_1.json')['rows'] if v['index']==i)
    path=base/'routes'/f'{i:04}.json.gz';assert files.sha(path)==record['record']
    route=json.loads(gzip.decompress(path.read_bytes()));job=route['identity']['job'];actions=route['row']['actions']
    old=files.read(survey.HERE/'cases'/f'{i:04}.json')
    e,s,f=loot.replay(elite.edition,job,[])
    def position():
        raw=e._raw.raw_base;n=chest.observer().audit(e._source._env);ids=e._source._backend.CARD_IDS;lookup=chest.core_pools()[0]
        streams=elite.reader().read(e._source._env,raw[6]==9);streams['relic']=chest.words(n['all_rng'][11])
        return dict(stats=list(raw[:26]),streams=streams,held=[[('PaperCrane' if chest.REL[k]=='PAPER_KRANE' else 'Boot' if chest.REL[k]=='THE_BOOT' else chest.relic_class(chest.REL[k])),v] for k,v in chest.relics(raw)],
                    belt=[chest.POTIONS.get(k) for k in raw[17:17+int(raw[16])]],
                    deck=[[ids[k-1],v] for k,v in chest.deck(raw)],pools={t:[lookup[chest.REL[r]] for r in n[t]] for t in ('common','uncommon','rare')})
    last=None
    for step,aid in enumerate(actions):
        event=reader().search(e._source._env)
        if event is not None:snapshot=position()
        if step==len(actions)-1:
            assert e._raw.packet_sha256==old['source'];pre=position()
        f=loot.step(s,f,aid)
        if event is not None and e._raw.raw_base[6]==9:last=dict(step=step,action=aid,phase=event[0],order=list(event[1]),encounter=event[2],state=snapshot)
    assert last and f.page=='REWARD_UNVERIFIED' and e._raw.packet_sha256==old['after_source']
    data=dict(job=job,old_signature=a['signature'],route=files.sha(path),source=old['source'],inputs=actions,
              search=last,pre_kill=pre,post=position(),physical=old['physical'],monsters=[x['id'] for x in old['enemies']])
    files.write(HERE/f'INPUT_{i}.json',data)
    print(i,last['step'],last['phase'],last['order'],data['monsters'],flush=True)
if __name__=='__main__':
    for i in CASES:capture(i)
