"""Compare the lethal/control original battles and exercise every formerly unreachable potion option."""
from tempfile import TemporaryDirectory
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..following_combat.capture import replay,step
from ..discovery_after_casualty import natural
from ...selection_inventory.card_potions import session as cards
from .source import HERE,campaign
from . import edition,rule

def run():
    origin=campaign.read(HERE/'SOURCE.json')
    case=next(r for r in campaign.read(HERE.parent/'discovery_after_casualty/CURRENT.json')['cases'] if r['index']==6830)
    e,s,f=replay(edition,case['job'],origin['prefix'])
    v=e._raw.raw_base
    pos,stacks,maximum=rule.pending(v,26)
    checks=[]
    def invalid(vector,action):
        assert rule.pending(tuple(vector),action) is None
        checks.append(action)
    for a in (0,105,170):
        invalid(v,a)
    for index,value in [(1253+6*6,0),(1045+3,3),(1045+1,30),(1045+1,6),(1045+6,0),(1045+rule.fight.STATUS['CURL_UP'],0),(rule.FIELD['status_weak'],1),(rule.FIELD['status_strength'],2)]:
        b=list(v);b[index]=value;invalid(b,26)
    env=e._source._env
    nonlethal=env.clone()
    with TemporaryDirectory() as temp:
        control=rule.build(temp,HERE/'control.cpp','_r7_louse_control')
    control.raise_control_hp(env,nonlethal)
    assert not rule.physical().settle(env,pos,stacks,maximum)
    move=next(x.simulator_id for x in e._raw.bindings if x.policy_id==26)
    assert nonlethal.step(move)
    assert not rule.physical().settle(nonlethal,pos,stacks,24)
    nr=rule.fight.r3.ordinary.rows(nonlethal.observe())[pos]
    real24=campaign.read(HERE/'ORIGINAL_24.json')['rows'][1]['actors'][pos]
    assert (nr[1],nr[3])==(real24['hp'],real24['block'])==(3,11)
    real12=campaign.read(HERE/'ORIGINAL_12.json')['rows']
    actual=[]
    for i,row in enumerate(origin['states']):
        f=step(s,f,row['action'])
        k=rule.fight.r3.ordinary.rows(e._source._env.observe())[pos]
        public=rule.fight.r3.ordinary.rows(f.state.vector)[pos]
        assert (k[1],k[3],public[1],public[3])==(0,0,0,0)
        if i<2:
            original=real12[i+1]['actors'][pos]
            assert (public[1],public[3])==(original['hp'],original['block'])
        actual.append(dict(command=row['action'],hp=int(k[1]),block=int(k[3]),
            public_curl=int(public[rule.fight.STATUS['CURL_UP']]),physical_curl=int(k[rule.fight.STATUS['CURL_UP']]),
            public_actions=[i for i,x in enumerate(f.supported_actions) if x],gaps=f.action_gaps))
    choices=actual[-1]['public_actions']
    assert choices==[110,111,112,177]
    branches=[]
    for a in choices:
        e,s,f=replay(edition,case['job'],case['prefix'])
        start=cards.extension().cards(e._source._env)
        ids={c[1] for pile in start for c in pile}
        card=None if a==177 else e._raw.choice_metadata['choices'][a-110]['card_identity']['observation_id']
        f=step(s,f,a)
        added=[c for group in cards.extension().cards(e._source._env) for c in group if c[1] not in ids]
        assert (not added) if card is None else (len(added)==1 and added[0][0]==card and added[0][4]==min(0,added[0][3]))
        branches.append(dict(a=a,added=added,successors=[i for i,x in enumerate(f.supported_actions) if x],gaps=f.action_gaps))
    result=bind(natural.one,edition=edition)(case)
    assert result['unchanged_prefix']
    campaign.write(HERE/'CHECK.json',dict(edition=edition.interface_signature().state_sha256,negative=len(checks)+2,
        old_kernel_block=origin['states'][0]['actors'][pos]['block'],original_12=real12,
        original_nonlethal=real24,nonlethal_blocks=int(nr[3]),frames=actual,branches=branches,natural=result))
    print(result,flush=True)
if __name__=='__main__':run()
