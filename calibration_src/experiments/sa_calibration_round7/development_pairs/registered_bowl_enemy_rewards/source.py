"""Capture natural regular-room loot inputs, live potion/card streams, and every Looter purse before victory."""
import gzip,json
from pathlib import Path
from ..registered_elite_generation import source as elite
from ..registered_looter_bowl import capture as loot
from ..registered_adventurer_rewards import source as ev
from ..registered_family_reward_origins import survey
from ..registered_cursed_chests import capture as chest
from ..registered_louse_choke.session import battle
HERE=Path(__file__).resolve().parent
CASES=(3779,5965,6709,9163,9449)
files=elite.files
def trial(i):
    a=files.read(elite.OLD/'AUDIT_367.json');base=elite.OLD/'cohort'/a['signature']/a['runner']
    record=next(v for v in files.read(base/'RESULT_0_of_1.json')['rows'] if v['index']==i)
    path=base/'routes'/f'{i:04}.json.gz';assert files.sha(path)==record['record']
    r=json.loads(gzip.decompress(path.read_bytes()));job=r['identity']['job'];actions=r['row']['actions'];old=files.read(survey.HERE/'cases'/f'{i:04}.json')
    e,s,f=loot.replay(elite.edition,job,actions[:-1]);v=e._raw.raw_base;env=e._source._env
    assert e._raw.packet_sha256==old['source'] and v[5:10]==(20,9,1,5,0)
    slots=[int(v[k]) for k in range(993,1253,52)]
    raw_purses=list(loot.observer().values(env,f.engine_steps,slots))
    actors=battle.r3.ordinary.observer().inspect(env)['rows']
    def stats(v):
        names=e._source._backend.CARD_IDS
        return dict(stats=list(v[:26]),deck=[[names[k-1],u] for k,u in chest.deck(v)],
                    held=[[('Girya' if chest.REL[k]=='GIRYA' else chest.relic_class(chest.REL[k])),n] for k,n in chest.relics(v)],
                    belt=[chest.POTIONS.get(k) for k in v[17:17+int(v[16])]])
    desc=stats(v);before=elite.reader().read(env,True)
    new=loot.step(s,f,actions[-1]);w=e._raw.raw_base
    assert e._raw.packet_sha256==old['after_source'] and new.page=='REWARD_UNVERIFIED'
    result=dict(job=job,old_route=files.sha(path),signature=a['signature'],inputs=actions,pre=desc,post=stats(w),
                streams=before,after_streams=elite.reader().read(env,False),actors=actors,final_actors=old['enemies'],purses=raw_purses,physical=old['physical'])
    files.write(HERE/f'INPUT_{i}.json',result)
    print(i,[(m['id'],m['hp']) for m in actors],raw_purses,actions[-1],flush=True)
if __name__=='__main__':
    for i in CASES:trial(i)
