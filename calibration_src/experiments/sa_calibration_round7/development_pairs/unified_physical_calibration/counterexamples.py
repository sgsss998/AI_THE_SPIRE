"""Re-execute the sealed original comparisons against the joined public model; output only in this release."""
import json
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import edition, core_entry, campaign
from ..chest_forge_mushroom import originals as base_loot
from ..floor_ten_shop import paired as shop, edition as parent
from ..joint_death_cases import paired as split
from ..incense_elite_reward import verify as incense
from ..mushroom_discard_picker import paired as memory
from ..mushroom_discard_picker.reward import paired as reward
from ..act_two_registered_grids import paired as city
from ..registered_permanent_grids import verify as star
from ..act_four_edits import paired as fourth, compatibility
from ..act_four_edits.rebirth import branches as rebirth
from ..casualty_and_endgame import deep_audit

HERE = campaign.HERE
class Proxy:
    def __init__(self, base, **names):
        self.base=base
        self.__dict__.update(names)
    def __getattr__(self, name):
        return getattr(self.base,name)

def json_value(x):
    return json.loads(json.dumps(x))

def save(name, data):
    campaign.files.write(HERE/('PROOF_'+name+'.json'),dict(signature=edition.interface_signature().state_sha256,results=data))

def captured(fn, **bindings):
    output=[]
    def writer(path, report):
        output.append(report)
    bind(fn, **{k:v(writer) for k,v in bindings.items()})()
    if len(output)!=1:
        raise AssertionError('Expected exactly one original-comparison result')
    return output[0]

def compatibility_probe():
    return captured(compatibility.run, dream_edition=lambda _:parent, retail_profile=lambda _:edition,
                    campaign=lambda w:Proxy(campaign.files,write=w))

def fourth_act():
    baseline=campaign.files.read(fourth.HERE/'PROFILE.json')
    win=campaign.files.read(fourth.HERE/'VICTORY_PAIR.json')
    expected=baseline['results']+win['results']
    out=[]
    io=Proxy(campaign.files,write=lambda path,report:out.append(report))
    bind(fourth.run,campaign=io)(edition,[r['case'] for r in expected],'ignored')
    assert json_value(out[0]['results'])==expected
    return dict(states=sum(len(r['states']) for r in expected),scenarios=[r['case'] for r in expected],
                cases=out[0]['results'],victory=campaign.files.read(fourth.HERE/'HEART_VICTORY.json'))

def phase():
    report=captured(rebirth.recover,edition=lambda _:edition,
        natural=lambda w:Proxy(rebirth.natural,campaign=Proxy(campaign.files,write=w)))
    assert json_value(report)==campaign.files.read(rebirth.HERE/'BRANCHES.json')
    return report

def twin():
    bind(deep_audit.run,edition=edition,campaign=campaign)()
    result=campaign.files.read(HERE/'DEEP_AUDIT.json')
    assert not result['issues'] and result['terminal_panache']==5 and result['signature']==edition.interface_signature().state_sha256
    return result

def death():
    run=bind(split.branch,edition=edition)
    rows=[run(i,n) for i in (566,1054) for n in (3,0)]
    assert json_value(rows)==campaign.files.read(split.source.HERE/'PAIRED.json')['branches']
    return rows

def shop_cases():
    names=tuple(shop.original.PLANS)
    return [bind(shop.run,edition=edition)(name) for name in names]

def incense_cases():
    return captured(incense.run,edition=lambda _:edition,campaign=lambda w:Proxy(campaign.files,write=w))

def memory_cases():
    return captured(memory.run,edition=lambda _:edition,check=lambda _:bind(memory.check,edition=edition),
        original=lambda w:Proxy(memory.original,campaign=Proxy(campaign.files,write=w)))

def reward_cases():
    return [bind(reward.run,edition=edition)(name) for name in reward.original.PLANS]

def city_cases():
    result=[]
    for i in (1052,2353):
        case=campaign.files.read(city.source.HERE/f'SOURCE_{i}.json')
        for name in city.original.SCRIPTS:
            if name.startswith('aug')==(i==1052):
                e,s,f=city.source.before(i,edition)
                result.append(bind(city.run_one,edition=edition)(name,e,s,f,case))
    return result

def astrolabe_cases():
    return captured(star.run,edition=lambda _:edition,capture=lambda w:Proxy(star.capture,campaign=Proxy(campaign.files,write=w)))

def inherited_loot():
    check=bind(base_loot.run,campaign=campaign,edition=edition,chest=bind(base_loot.chest,edition=edition))
    for label in ('493','4939','804'):
        check(label)
    return [campaign.files.read(HERE/f'ORIGINAL_{label}.json') for label in ('493','4939','804')]

STEPS=dict(compatibility=compatibility_probe,fourth=fourth_act,second_boss=twin,rebirth=phase,
           casualties=death,city=city_cases,shop=shop_cases,incense=incense_cases,picker=memory_cases,
           mushroom_reward=reward_cases,inherited=inherited_loot,astrolabe=astrolabe_cases)
if __name__=='__main__':
    import sys
    for name in sys.argv[1:] or STEPS:
        print('Checking',name,flush=True)
        save(name,STEPS[name]())
        print('Verified',name,flush=True)
