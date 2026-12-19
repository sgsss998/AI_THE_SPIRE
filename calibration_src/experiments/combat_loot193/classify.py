"""Replay the 65 reward stops of the seven 64-seed groups on their frozen game."""
from pathlib import Path
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from experiments.reward_resolution193.classify import enum,step
from .frozen import Frozen
from silent_env.silent_a20 import CurrentLegalitySession,GoldMaskSession,bind_death_settlement,CurrentPolicySession,EventSession
def make(e):return CurrentLegalitySession(GoldMaskSession(bind_death_settlement(CurrentPolicySession(EventSession(e)))))
HERE=Path(__file__).resolve().parent
DIR=HERE.parent/'compact_silent_a20/choice_receipts'
def records():
    return [r for name in ('DIAGNOSTIC','HOLDOUT','PREVIOUS_UNSEEN','REPEAT','LAST_FRESH','EXTENDED','FRESH')
            for r in json.loads((DIR/f'{name}.json').read_bytes())['runs'] if r['page']=='REWARD_UNVERIFIED']
def inspect(r):
    e=Frozen();s=make(e);f=s.reset(r['seed'])
    for a in r['actions']:
        p=f;f=step(s,f,a)
    assert f.page=='REWARD_UNVERIFIED' and not(f.done or any(f.supported_actions))
    v=e._raw.raw_base;w=p.state.vector
    return dict(seed=r['seed'],steps=len(r['actions']),hp=v[:3],floor=v[3],room=enum('Room',v[8]),origin=p.page,
        event=enum('Event',w[9]) if w[9] else None,selected=a,layout=[(m['kind_name'],m['parameters'],bool(m['legal'])) for m in e._raw.choice_metadata['choices']],
        enemies=[enum('MonsterId',w[j]) for j in range(993,1253,52) if w[j]],potions=v[16:22],
        relic_before=[(enum('RelicId',w[j]),w[j+1]) for j in range(32,112,2) if w[j]],
        relic_after=[(enum('RelicId',v[j]),v[j+1]) for j in range(32,112,2) if v[j]],
        before=w[:24],after=v[:24])
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=5) as p:rows=list(p.map(inspect,records()))
    assert len(rows)==65
    (HERE/'STOPS.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(Counter((x['room'],x['event']) for x in rows));print(Counter(str(x['relic_after']) for x in rows if x['room']=='MONSTER'))
