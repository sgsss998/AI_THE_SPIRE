from pathlib import Path
import gzip,json
from .. import edition,baseline
from ..register import HERE
from ....development_rewards.encounters.session import enemy_receipt
from ....shop_range.audit import REL,POT
from ...following_combat.capture import replay
def collect():
    out=[]
    for case in baseline.cases():
        ix=case['index'];row=json.load(gzip.open(HERE/f'route-{ix}.json.gz'))
        if row['page']!='REWARD_UNVERIFIED':continue
        e,s,f=replay(edition,case['job'],row['actions']);v=e._raw.raw_base;env=e._source._env
        items=[list(v[z:z+6]) for z in range(322,706,6) if v[z]]
        held=[[REL.get(v[z]),v[z+1]] for z in range(32,112,2) if v[z]]
        out.append(dict(index=ix,seed=case['seed'],hp=v[0],gold=v[2],floor=v[3],belt=[POT.get(v[z]) if v[z] else None for z in (17,18)],held=held,raw=items,actors=enemy_receipt(env,e._raw.engine_steps)))
        print(ix,items,held,flush=True)
    (Path(__file__).parent/'PHYSICAL.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':collect()
