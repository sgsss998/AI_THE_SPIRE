"""Replay the historical smoked victory and two actual development rewards; try every card and award."""
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha
from .. import campaign,timed_offers,timed_encounters
from ..wall.verify import step,legal
from ..death_family.verify import to
from ..seven_runner.regression import replay
from ..development_rewards.encounters import session as rooms
from .inspect_cases import histories

HERE=Path(__file__).resolve().parent
SMOKE,ECTO,COIN=4000025,6052978645707300996,4702356537067780413
OPS={SMOKE:[('proceed',)],ECTO:[('proceed',),('gold','back','proceed'),('card0','gold','proceed'),
    ('gold','card1','proceed'),('card2','proceed')],COIN:[('proceed',),('relic','gold','green','potion','card0','proceed'),
    ('green','potion','gold','relic','card1','proceed'),('potion','relic','green','card2','proceed'),('back','proceed')]}

def original():
    assert sha(JAR)==RETAIL
    src=dump(('relics.OldCoin','characters.AbstractPlayer','potions.SmokeBomb','screens.CombatRewardScreen'))
    targets=[('relics.OldCoin','onEquip()V',['300','gainGold']),('characters.AbstractPlayer','gainGold(I)V',['Ectoplasm','RETURN']),
             ('potions.SmokeBomb','use(',['AbstractRoom.smoked','isEscaping']),
             ('screens.CombatRewardScreen','openCombat(Ljava/lang/String;Z)',['.smoke:Z','setupItemReward','ProceedButton.show'])]
    findings={}
    for cls,prefix,need in targets:
        body=next(v for k,v in src[cls].items() if k.startswith(prefix))
        assert all(any(x in s for s in body) for x in need)
        findings[cls]=[s for s in body if any(k in s for k in need)]
    return findings

def trace_rows():
    inp=HERE/'INPUTS.json'
    if inp.is_file():return campaign.read(inp)
    pool={}
    for r in histories():
        if r['seed'] in OPS and r['seed'] not in pool:
            pool[r['seed']]=dict(seed=r['seed'],actions=r['actions'])
        if len(pool)==len(OPS):break
    assert len(pool)==len(OPS)
    campaign.write(inp,list(pool.values()))
    return list(pool.values())

def branches(row):
    seed=row['seed']
    _,_,old=to(timed_offers,seed,row['actions'])
    assert old.page=='REWARD_UNVERIFIED' and not legal(old)
    proofs=[]
    for path in OPS[seed]:
        engine,session,f=to(timed_encounters,seed,row['actions'])
        assert f.page=='COMBAT_REWARD' and f.policy_mask==f.supported_actions
        funds=f.state.vector[2]
        history=[]
        for operation in path:
            owner=engine._inner.delegate._reward
            def select(op):
                return next(a for a,(kind,j) in owner.choices.items() if kind==op)
            if operation.startswith('card') or operation=='back':
                f=step(session,f,select('open'));owner=engine._inner.delegate._reward
                assert legal(f)==[110,111,112,177] or (seed==COIN and 105 in legal(f))
            before=f.state.vector
            if operation.startswith('card'):
                k=int(operation[-1]);a=110+k;face=before[323+k*6:325+k*6]
            else:a=select(operation)
            f=step(session,f,a);v=f.state.vector
            assert f.policy_mask==f.supported_actions and legal(f)
            if operation.startswith('card'):assert rooms.game.deck(v)==rooms.game.deck(before)+(face,)
            if operation=='green':assert not before[13] and v[13]==1
            if operation=='relic':assert v[2]==before[2]+300 and rooms.game.relics(v)[-1]==(155,0)
            if operation=='gold':assert v[2]==before[2]+(0 if seed==ECTO else 30)
            if operation=='potion':assert not before[17] and v[17]==40
            if operation=='proceed':
                assert v[6:9]==((6,0,8) if seed==ECTO else (5,0,before[8]))
                if seed==ECTO:assert f.page=='BOSS_CHEST_ROOM' and v[3]==before[3]+1
            history.append(dict(operation=operation,public_action=a,after_page=f.page,gold=v[2],belt=v[17:22],key=v[13],deck=v[22]))
        proofs.append(history)
    return dict(seed=seed,prior_page=old.page,actions_before=len(row['actions']),branches=proofs)

def run():
    oracle=original()
    cases=[branches(r) for r in trace_rows()]
    original_rows=campaign.read(campaign.HERE.parent/'sa_calibration_round6/regression/RESULT.json')['records']
    prior=next(r for r in original_rows if r['seed']==SMOKE)
    module='experiments.sa_calibration_round7.timed_encounters'
    continued=replay((module,timed_encounters.interface_signature().observation_dimension,dict(prior,cap=2500)))
    campaign.write(HERE/'RESULT.json',dict(original_binary=RETAIL,original_rules=oracle,cases=cases,
        continued={k:continued[k] for k in ('seed','engine_floor','reason','page','actions','cause')}))
    print([(r['seed'],len(r['branches'])) for r in cases],continued['engine_floor'],continued['reason'])

if __name__=='__main__':run()
