"""Replay every stopped trajectory before classifying its actual visible source."""
from collections import Counter
from pathlib import Path
import json
from concurrent.futures import ProcessPoolExecutor
from experiments.stolen_gold193.session import GoldEngine
from silent_env.silent_a20 import GoldPolicySession,EventSession,GoldMaskSession,bind_death_settlement

def baseline(engine):
    if type(engine) is not GoldEngine:raise TypeError("Expected the frozen gold-only engine")
    return GoldMaskSession(bind_death_settlement(GoldPolicySession(EventSession(engine))))
from experiments.ordinary_reward_inventory193.verify import step
from silent_env.observation import schema

HERE=Path(__file__).resolve().parent
COL=HERE.parent/'compact_silent_a20/gold'
ENUM=schema()['enums']
def enum(k,w):
    return next((n for n,v in ENUM[k].items() if v+1==w),f'?{w}')
def data():
    blocks=[json.loads((COL/f'{name}.json').read_bytes())['runs'] for name in ('DIAGNOSTIC','HOLDOUT','PREVIOUS_UNSEEN','REPEAT','FRESH')]
    return [r for batch in blocks for r in batch if r['page']=='REWARD_UNVERIFIED']
def inspect(run):
    e=GoldEngine();s=baseline(e);f=s.reset(run['seed']);prev=None
    for a in run['actions']:
        prev=f;f=step(s,f,a)
    assert f.page=='REWARD_UNVERIFIED' and not f.done
    v=e._source._current.raw_base
    raw=e._source._current
    out=dict(seed=run['seed'],actions=len(run['actions']),floor=v[3],screen=v[6:10],prior=prev.page,prior_screen=prev.state.vector[6:10],room=enum('Room',v[8]) if 'Room' in ENUM else v[8],chosen=run['actions'][-1],
        selected_row=list(prev.state.vector[322+6*(run['actions'][-1]-110):328+6*(run['actions'][-1]-110)]) if 110<=run['actions'][-1]<170 else None,
        prior_event=enum('Event',prev.state.vector[9]) if prev.state.vector[9] else None,prior_values=prev.state.vector[:10],pouch=v[16:22],relics=[(enum('RelicId',v[32+i*2]),v[33+i*2]) for i in range(int(v[23]))],enemy=[enum('MonsterId',prev.state.vector[k]) for k in range(993,1253,52) if prev.state.vector[k]],
        rows=[(z['kind_name'],list(z['parameters']),z['legal']) for z in raw.choice_metadata['choices']],event=str(raw.event_public)[:650] if hasattr(raw,'event_public') else '',gaps=f.action_gaps)
    return out
if __name__=='__main__':
    rows=data()
    with ProcessPoolExecutor(max_workers=5) as pool:results=list(pool.map(inspect,rows))
    (HERE/'STOPS.json').write_text(json.dumps(results,indent=2)+'\n')
    c=Counter((r['prior'],r['screen'][2],tuple(x[0] for x in r['rows'])) for r in results)
    print(len(results),c)
