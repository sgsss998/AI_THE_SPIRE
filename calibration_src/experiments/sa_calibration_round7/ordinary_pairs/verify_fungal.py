"""Match each newly offered action to the actual physical fight after each simultaneous effect."""
from hashlib import sha256
from types import SimpleNamespace
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from .. import campaign,physical_cards_and_bronze as base
from ..death_family.verify import to,step
from ..wall.verify import legal
from . import fungal_effects as family

def run():
    module=SimpleNamespace(make_engine=base.make_engine,make_session=lambda e:family.attach(base.make_session(e)))
    rows=[]
    for seed in (3954898568915420294,983492775465905875,5051018408248940847):
        prefix=campaign.read(campaign.HERE/'development_pairs'/'remaining-v67'/f'{seed}.json')['actions']
        _,_,old=to(base,seed,prefix)
        e,s,f=to(module,seed,prefix)
        assert not legal(old)
        print(seed,legal(f),f.action_gaps,flush=True)
        assert legal(f) and not f.action_gaps
        raw={b.policy_id:b.simulator_id for b in e._raw.bindings}
        assert set(raw)==set(legal(f))
        paths=[]
        for a in legal(f):
            other,ss,first=to(module,seed,prefix)
            expected=other._source._env.clone()
            assert expected.is_valid(raw[a]) and expected.step(raw[a])
            end=step(ss,first,a)
            assert tuple(expected.observe())==other._raw.raw_base
            paths.append(dict(a=a,physical=raw[a],page=end.page,next_actions=legal(end)))
        rows.append(dict(seed=seed,old_actions=legal(old),after=legal(f),paths=paths))
    rules={'powers.SporeCloudPower#onDeath':['ApplyPowerAction','VulnerablePower'],
           'powers.CorpseExplosionPower#onDeath':['DamageAllEnemiesAction','maxHealth'],
           'cards.green.DaggerSpray#use':['DamageAllEnemiesAction'],
           'relics.GremlinHorn#onMonsterDeath':['DrawCardAction','GainEnergyAction']}
    signatures={}
    for selector,terms in rules.items():
        cls,method=selector.split('#');lines=next(iter(dump((selector,))[cls].values()))
        assert all(any(term in ln for ln in lines) for term in terms),(selector,terms)
        signatures[selector]=sha256('\n'.join(lines).encode()).hexdigest()
    campaign.write(campaign.HERE/'ordinary_pairs'/'FUNGAL.json',dict(original=RETAIL,rule_sha256=signatures,branches=rows))
if __name__=='__main__':run()
