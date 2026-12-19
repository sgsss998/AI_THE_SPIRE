"""Follow the verified Guardian pickup to the next independent second-act reward from both known versions."""
import gzip,json
from pathlib import Path
from ..registered_343_reward_origins import capture as common
from ..registered_ectoplasm_guardian_bowl import candidate as first
from ..registered_combat_and_merchant_gifts import edition
from ..registered_elite_generation import source as elite
HERE=Path(__file__).resolve().parent
files=elite.files

def capture(module,data,moves):
    e,s,f=elite.loot.replay(module,data['job'],moves[:-1])
    raw=e._raw.raw_base;env=e._source._env
    before=common.prior.bell.earlier.snap(e,f)
    before['stats']=list(raw[:26]);before['streams']=dict(elite.reader().read(env,True),relic=before['rng'])
    before['actors']=common.prior.battle.r3.ordinary.observer().inspect(env)['rows']
    action=moves[-1]
    card=rank=None
    if 0<=action<100:
        k=1253+6*(action%10)
        if raw[k]:card,rank=e._source._backend.CARD_IDS[int(raw[k])-1],raw[k+1]
    before['last']=dict(card=card,rank=rank,action=action,battle=list(raw[898:993]))
    if action==170:
        before['last']['hand']=[[e._source._backend.CARD_IDS[int(raw[k])-1], int(raw[k+1])]
                                for k in range(1253,1253+10*6,6) if raw[k]>0]
    f=elite.loot.step(s,f,moves[-1])
    after=common.prior.bell.earlier.snap(e,f)
    after['streams']=dict(elite.reader().read(env,False),relic=after['rng'])
    return before,after,common.prior.native_rights(e)

def run():
    root=HERE.parent/'registered_ectoplasm_guardian_bowl'
    source=root/'INPUT_5965.json';prior=files.read(source);route=root/'ROUTE_5965.json.gz'
    raw=json.loads(gzip.decompress(route.read_bytes()));moves=raw['actions']
    assert moves[:len(prior['inputs'])]==prior['inputs'] and len(moves)==302 and raw['engine_floor']==18
    old=capture(first,prior,moves)
    new=capture(first.wrap(edition),prior,moves)
    assert old==new and old[1]['page']=='REWARD_UNVERIFIED'
    before,after,rights=new
    out=dict(index=5965,job=prior['job'],inputs=moves,source_route=files.sha(route),parent_343=edition.interface_signature().state_sha256,
             pre=before['physics'],post=after['physics'],before=before,after=after,physical=rights,post_streams=after['streams'])
    files.write(HERE/'INPUT_5965.json',out)
    print(before['held'],before['actors'],before['last']['card'],rights,flush=True)
if __name__=='__main__':run()
