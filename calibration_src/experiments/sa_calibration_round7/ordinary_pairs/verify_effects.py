"""Check the first physical divergence, all restored controls, and rejected corrupted transitions."""
from hashlib import sha256
from dataclasses import replace
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import RETAIL,JAR,dump
from .. import campaign,complete_ordinary_parties as old,settled_parties_and_shops as candidate
from ..wall.verify import legal
from ..death_family.verify import to,step
from . import horn,poisoned_boss as split
from .verify import SAMPLES

SLIMES=(7585157208640538230,6694015129138456948)
HORNS=(3954898568915420294,983492775465905875)

def changed(frame,ix):
    values=list(frame.state.vector);values[ix]+=1
    return replace(frame,state=replace(frame.state,vector=tuple(values)))

def original():
    rules={'relics.GremlinHorn#onMonsterDeath':('GainEnergyAction','DrawCardAction','ICONST_1'),
        'powers.VulnerablePower#atDamageReceive':('DamageType.NORMAL',),
        'actions.unique.PoisonLoseHpAction#update':('HP_LOSS','damage'),
        'monsters.exordium.SlimeBoss#takeTurn':('SpikeSlime_L.<init>','AcidSlime_L.<init>','currentHealth'),
        'relics.MercuryHourglass#atTurnStart':('THORNS','ICONST_3','DamageAllEnemiesAction'),
        'powers.NoxiousFumesPower#atStartOfTurnPostDraw':('PoisonPower','isDying')}
    assert campaign.sha(JAR)==RETAIL
    out={}
    for name,terms in rules.items():
        body=next(iter(dump((name,))[name.split('#')[0]].values()))
        assert all(any(word in line for line in body) for word in terms)
        out[name]=dict(sha256=sha256('\n'.join(body).encode()).hexdigest(),effects=list(terms))
    return out

def test(seed):
    saved=campaign.read(SAMPLES/f'{seed}.json')
    prefix=saved['actions'];action=prefix[-1]
    _,_,blocked=to(old,seed,prefix)
    assert not legal(blocked) and blocked.action_gaps
    e,s,prior=to(candidate,seed,prefix[:-1]);cards=horn.cards(e)
    f=step(s,prior,action)
    assert legal(f) and f.supported_actions==f.policy_mask and not f.action_gaps
    if seed in SLIMES:
        e0,s0,pre=to(old,seed,prefix[:-1]);actual=step(s0,pre,action)
        # Older public output still exposes the raw placeholder in the center.
        assert pre.state.vector[993]==split.boss.PARENT and actual.state.vector[1045]==split.boss.INVALID
        rule=split.receipt(pre,actual,action)
        assert rule and rule[1]==f.state.vector[1045:1097]
        assert not any(split.receipt(pre,changed(actual,i),action) for i in (994,995,1098,1099,1097+split.poison.POISON))
        effects=dict(boss_before=pre.state.vector[994],spawn_health=f.state.vector[995],child_hp=f.state.vector[994],
                     child_poison=f.state.vector[993+split.poison.POISON],counterexamples=5)
    else:
        target,source=divmod(action-10,10)
        piles=horn.cards(e)
        assert horn.gain(prior,f,source,target,cards,piles)
        assert not horn.gain(prior,changed(f,901),source,target,cards,piles)
        assert not horn.gain(prior,f,source,target,cards,(piles[0][::-1],*piles[1:]))
        effects=dict(attack=cards[0][source],drawn=cards[2][-1],energy=[prior.state.vector[901],f.state.vector[901]],counterexamples=2)
    bindings={b.policy_id:b.simulator_id for b in e._raw.bindings}
    assert set(bindings)==set(legal(f))
    paths=[]
    for a in legal(f):
        other,session,start=to(candidate,seed,prefix)
        raw=other._source._env.clone()
        assert raw.is_valid(bindings[a]) and raw.step(bindings[a])
        end=step(session,start,a)
        assert tuple(raw.observe())==tuple(other._source._current.raw_base)
        paths.append(dict(action=a,backend=bindings[a],new_page=end.page,new_floor=end.state.vector[3],
                          health=end.state.vector[0],next_actions=legal(end)))
    return dict(seed=seed,floor=f.state.vector[3],before_actions=legal(blocked),after_actions=legal(f),branches=paths,effects=effects)

def main():
    methods=original()
    rows=[test(seed) for seed in (*SLIMES,*HORNS)]
    campaign.write(Path(__file__).with_name('EFFECTS.json'),dict(edition=candidate.__name__,original_build=RETAIL,
                   methods=methods,rows=rows))
    print([(r['seed'],len(r['branches'])) for r in rows],flush=True)
if __name__=='__main__':main()
