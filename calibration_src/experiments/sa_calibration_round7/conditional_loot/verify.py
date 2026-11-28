"""Check both claim orders, each upgrade/physical bottle target, optional exit and blocked money."""
import json
import sqlite3
from pathlib import Path
from . import session as rules
from .. import campaign,timed_fires,timed_gifts
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..bottled_treasure import session as bottle,verify as original
from ..reward_carry import original as green
from ..development_rewards.encounters import session as room

HERE=Path(__file__).resolve().parent
SEEDS=(6252756528299475402,7399469693894584683)

def inputs():
    file=HERE/'INPUTS.json'
    if file.is_file():return json.loads(file.read_text())
    folder=campaign.RUNS/'discovery-mix-1000-v54'
    with sqlite3.connect('file:'+str(folder/'progress.sqlite3')+'?mode=ro',uri=True) as db:
        data={r['seed']:r['actions'] for line, in db.execute('select data from episodes') if (r:=json.loads(line))['seed'] in SEEDS}
    assert set(data)==set(SEEDS)
    items=[dict(seed=k,actions=data[k]) for k in SEEDS]
    campaign.write(file,items)
    return items

def afford(owner,op):
    return next(a for a,(name,_) in owner.choices.items() if name==op)

def verify(row):
    seed=row['seed'];is_key=seed==SEEDS[1]
    acts=row['actions'];_,_,bad=to(timed_gifts,seed,acts)
    assert bad.page=='REWARD_UNVERIFIED' and not legal(bad)
    branches=[]
    choices=['leave','gold','relic','back','card0','card1','card2']
    if is_key: choices+=['key','key_first']+['bottle'+str(k) for k in range(7)]
    for branch in choices:
        e,s,f=to(timed_fires,seed,acts)
        baseline=f;env=e._source._env
        expected=[110,111,112,113,171] if is_key else [110,111,112,171]
        assert f.page=='COMBAT_REWARD' and legal(f)==expected and f.policy_mask==f.supported_actions
        def choose(op):
            nonlocal f
            owner=e._inner.delegate._reward
            f=step(s,f,afford(owner,op))
        if branch=='leave':
            choose('proceed')
        elif branch=='gold':
            choose('gold')
            assert f.state.vector[2]==(70 if is_key else 19)
        elif branch in ('key','key_first'):
            choose('green')
            assert f.state.vector[13]==1
            if branch=='key_first':
                choose('relic')
                idx=e._source._elite_bottle_slots[0][0]
                f=step(s,f,110)
                assert int(f.state.vector[3116])==idx+1 and f.state.vector[13]==1
        elif branch.startswith('bottle') or branch=='relic':
            choose('relic')
            if is_key:
                j=int(branch[6:] or 0) if branch.startswith('bottle') else 0
                assert legal(f)==list(range(110,117)) and f.policy_mask==f.supported_actions
                before=list(bottle.observer().deck(env));idx=e._source._elite_bottle_slots[j][0]
                assert not before[idx][3] and f.state.vector[13]==0
                before[idx]=(*before[idx][:3],True)
                f=step(s,f,110+j)
                assert list(bottle.observer().deck(env))==before and f.state.vector[3116]==idx+1
                choose('green')
                assert f.state.vector[13]==1
            else:assert room.game.relics(f.state.vector)==room.game.relics(baseline.state.vector)+((rules.URN,0),)
        else:
            choose('open')
            assert legal(f)==[110,111,112,177] and f.policy_mask==f.supported_actions
            if branch=='back':choose('back')
            else:
                k=int(branch[-1]);owner=e._inner.delegate._reward;op,j=owner.choices[110+k]
                item=owner.rows[j];before=room.game.deck(f.state.vector)
                f=step(s,f,110+k)
                assert room.game.deck(f.state.vector)==before+((int(item[1]),int(item[2])),)
        if branch!='leave':
            assert f.page=='COMBAT_REWARD' and f.policy_mask==f.supported_actions
            choose('proceed')
        assert f.state.vector[6]==5 and legal(f)
        branches.append(dict(branch=branch,health=int(f.state.vector[0]),gold=int(f.state.vector[2]),
            emerald=int(f.state.vector[13]),bottled_skill=int(f.state.vector[3116]),map_choices=legal(f)))
    return dict(seed=seed,actions_before=len(acts),old_page=bad.page,branches=branches)

def main():
    results=[verify(r) for r in inputs()]
    source=json.loads((HERE.parent/'development_rewards/encounters/RETAIL.json').read_text())
    assert source['ectoplasm'] and source['dead_adventurer']
    campaign.write(HERE/'RESULT.json',dict(cases=results,original_event=source['dead_adventurer'],
        original_ectoplasm=source['ectoplasm'],original_bottle=original.original(),
        original_emerald='../reward_carry/ORIGINAL.json',original_urn='../late_shops/acquisitions/ORIGINAL.json'))
    print([len(r['branches']) for r in results])
if __name__=='__main__':main()
