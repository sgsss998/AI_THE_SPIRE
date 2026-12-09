"""Search complete and partial menus alike for legal belt operations missing from hand decisions."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from .. import combat_targets_and_loot as runtime
from ..campaign import RUNS,write
from ..triage import rows
from ..wall.verify import step
from ..shop_range.audit import POT
HERE=Path(__file__).resolve().parent

def trajectory(r):
    e=runtime.make_engine();s=runtime.make_session(e);f=s.reset(r['seed']);out=[]
    for i,aid in enumerate(r['actions']):
        raw=e._raw
        if f.page in ('DELEGATED','SETUP_HAND') and raw and (raw.hand_order.active or f.page=='SETUP_HAND'):
            meta=raw.choice_metadata['selection'];v=f.state.vector
            belt=[POT.get(int(k)) for k in v[17:17+int(v[16])]];ids=[j for j,ok in enumerate(f.supported_actions) if ok]
            flags=[k for k in range(105,105+len(belt)) if belt[k-105] and k not in ids]
            out.append(dict(index=i,task=meta['task_name'],page=f.page,selected=int(v[28]),required=meta['pick_count'],
                            slots=len(raw.choice_metadata['choices']),belt=belt,full=f.policy_mask is not None,
                            missing_drop=flags,legal=ids,gaps=f.action_gaps))
        f=step(s,f,aid)
    return dict(seed=r['seed'],strategy=r['strategy'],observations=out)

def main():
    src=[r for _,r in rows(RUNS/'discovery-300-v34')];assert len(src)==300
    with ProcessPoolExecutor(3) as workers:data=list(workers.map(trajectory,src,chunksize=2))
    obs=[v for r in data for v in r['observations']];print(len(obs),Counter((v['task'],v['full']) for v in obs if v['missing_drop']))
    write(HERE/'ALL_HANDS.json',dict(games=len(data),decisions=len(obs),with_hand=[r for r in data if r['observations']]))
if __name__=='__main__':main()
