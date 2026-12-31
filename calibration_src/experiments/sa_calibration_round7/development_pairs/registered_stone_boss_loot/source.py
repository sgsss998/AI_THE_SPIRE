"""Recover the actual reward RNG and the surviving physical monsters of both Act I boss routes."""
from pathlib import Path
import gzip,json
from ..registered_bowl_enemy_rewards import source as bowl
from ..registered_adventurer_rewards import source as dead
from ..registered_hexaghost_reward import source as boss
from ..registered_cursed_chests import capture as chest
from ..registered_family_reward_origins import survey
from ...linked_loot import bottle
HERE=Path(__file__).resolve().parent
files=dead.files
CASES=(5608,8274)
def run(i):
    a=files.read(dead.elite.OLD/'AUDIT_367.json');base=dead.elite.OLD/'cohort'/a['signature']/a['runner']
    entry=next(v for v in files.read(base/'RESULT_0_of_1.json')['rows'] if v['index']==i)
    path=base/'routes'/f'{i:04}.json.gz';assert files.sha(path)==entry['record']
    r=json.loads(gzip.decompress(path.read_bytes()));job=r['identity']['job'];actions=r['row']['actions'];old=files.read(survey.HERE/'cases'/f'{i:04}.json')
    e,s,f=dead.loot.replay(dead.elite.edition,job,actions[:-1]);v=e._raw.raw_base;env=e._source._env
    assert e._raw.packet_sha256==old['source']
    actors=bowl.battle.r3.ordinary.observer().inspect(env)
    def stats(v):
        ids=e._source._backend.CARD_IDS
        return dict(stats=list(v[:26]),deck=[[ids[k-1],u] for k,u in chest.deck(v)],
                    held=[[chest.relic_class(chest.REL[k]),n] for k,n in chest.relics(v)],
                    belt=[chest.POTIONS.get(k) for k in v[17:17+int(v[16])]])
    before=dict(stats(v),streams=dead.elite.reader().read(env,True),bottles=sorted(j for j,(k,u,m,b) in enumerate(bottle.observer().deck(env)) if b))
    after=dead.loot.step(s,f,actions[-1]);w=e._raw.raw_base
    assert after.page=='REWARD_UNVERIFIED' and e._raw.packet_sha256==old['after_source']
    out=dict(job=job,old_signature=a['signature'],route=files.sha(path),source=old['source'],inputs=actions,pre=before,post=stats(w),
             actors=actors,after_streams=dead.elite.reader().read(env,False),physical=old['physical'])
    files.write(HERE/f'INPUT_{i}.json',out);print(i,actions[-1],[(x['id'],x['hp'],x['powers']) for x in actors['rows']],flush=True)
if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]):run(i)
