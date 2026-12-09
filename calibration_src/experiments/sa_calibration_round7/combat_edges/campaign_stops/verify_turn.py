from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from ... import episode,ordinary_relic_rewards
from ...oracles import physical
from ...triage import rows
from . import survey,verify_match,turn_candidate,enemy_turn

SEEDS={3665937048039557694:'spore',4790239287397999150:'angry',7585157208640538230:'curl'}
CHECKS={
 'powers.CurlUpPower#onAttacked':('currentHealth:I','IF_ICMPGE','DamageType.NORMAL','GainBlockAction'),
 'cards.green.DaggerThrow#use':('DamageAction','DrawCardAction','DiscardAction'),
 'cards.green.Strike_Green#use':('DamageAction',),
 'cards.green.Predator#use':('DamageAction','DrawCardNextTurnPower'),
 'powers.PoisonPower#atStartOfTurn':('PoisonLoseHpAction',),
 'powers.SporeCloudPower#onDeath':('VulnerablePower.<init>','isBattleEnding'),
 'powers.AngryPower#onAttacked':('DamageType.HP_LOSS','DamageType.THORNS','StrengthPower.<init>'),
 'actions.common.ApplyPowerAction#update':('isDeadOrEscaped','isDone'),
 'monsters.exordium.GremlinWarrior#die':('AbstractMonster.die','playDeathSfx'),
}
def sources():
    code=dump(tuple(CHECKS));out={}
    for name,terms in CHECKS.items():
        cl,fn=name.split('#');code_str='\n'.join(next(v for k,v in code[cl].items() if k.split('(')[0]==fn))
        assert all(x in code_str for x in terms),(name,terms)
        out[name]=dict(sha256=sha256(code_str.encode()).hexdigest(),terms=terms)
    assert survey.disk.sha(JAR)==RETAIL
    return dict(jar=RETAIL,checks=out)

def candidate_cases():
    return [r for _,r in rows(survey.ROOT/'runs/discovery-300-v17') if r['seed'] in SEEDS]

def verify(r):
    e,s,f,n=verify_match.replay(turn_candidate,r)
    assert n==len(r['actions'])
    old_e,_,old,old_n=verify_match.replay(ordinary_relic_rewards,r)
    assert not survey.deep.allowed(old) and n==old_n
    branches=[]
    for index,aid in enumerate(survey.deep.allowed(f)):
        if index:e,s,f,n=verify_match.replay(turn_candidate,r)
        g=survey.step(s,f,aid)
        assert not physical.audit_frame(g) and not physical.audit_transition(f,aid,g)
        branches.append(dict(aid=aid,after=episode.snapshot(g)))
    if SEEDS[r['seed']]=='angry':
        assert f.state.vector[993+enemy_turn.STATUS['STRENGTH']]==4 and old.state.vector[993+enemy_turn.STATUS['STRENGTH']]==6
    elif SEEDS[r['seed']]=='curl':
        assert f.state.vector[1097+3]==0 and f.state.vector[1097+enemy_turn.prior.CURL]==12
    else:
        assert f.state.vector[enemy_turn.prior.previous.VULN]==2 and f.state.vector[994]==0
    run=episode.trial(r['seed'],r['strategy'],runtime=turn_candidate,cap=2000,verify_repeat=True)
    assert run['determinism']['matched']
    return dict(seed=r['seed'],kind=SEEDS[r['seed']],strategy=r['strategy'],prefix=r['actions'],replayed=n,
                original_v20=old.action_gaps,before=episode.snapshot(old,True),restored=episode.snapshot(f,True),
                branches=branches,end={k:run[k] for k in ('reason','page','cause','engine_floor','determinism')},actions=len(run['actions']))

if __name__=='__main__':
    samples=candidate_cases();assert len(samples)==3
    with ProcessPoolExecutor(2) as pool:r=list(pool.map(verify,samples))
    survey.disk.write(survey.HERE/'TURN.json',dict(rows=r,retail=sources()))
    print([(x['seed'],x['end']['reason'],x['end']['engine_floor']) for x in r])
