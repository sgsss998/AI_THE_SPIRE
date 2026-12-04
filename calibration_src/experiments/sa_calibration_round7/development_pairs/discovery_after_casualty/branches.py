"""Exercise every restored choice and verify the new physical card, cost, resources, and legal successor."""
from .inspect_cases import HERE
from . import session
from ... import campaign
from ..following_combat.capture import step
from . import edition
from ...selection_inventory.card_potions import session as pot
from ...wall.verify import legal

def at(case):
    j=case['job'];spec=j['process_rng']
    e=edition.make_engine(process_words=spec['initial_words'],purchase_sound=spec['shop_pitch'])
    s=edition.make_session(e);f=s.reset(j['seed'])
    for a in case['prefix']:f=step(s,f,a)
    return e,s,f

def run():
    results=[]
    for case in campaign.read(HERE/'CURRENT.json')['cases']:
        e,s,f=at(case);opened=legal(f)
        if not opened:
            results.append(dict(index=case['index'],open=False,remaining=f.action_gaps));continue
        expected=[x[0] for x in case['physical_actions']]
        assert expected==opened and f.policy_mask==f.supported_actions
        branches=[]
        for a in opened:
            if a!=opened[0]:e,s,f=at(case)
            before=pot.extension().cards(e._source._env)
            old={c[1] for g in before for c in g};wire=None if a==177 else e._raw.choice_metadata['choices'][a-110]['card_identity']['observation_id']
            ctx=f.state.vector[:22]
            f=step(s,f,a)
            after=pot.extension().cards(e._source._env)
            added=[c for g in after for c in g if c[1] not in old]
            assert not added if wire is None else len(added)==1 and added[0][0]==wire and added[0][4]==min(0,added[0][3])
            assert f.state.vector[:22]==ctx
            branches.append(dict(action=a,wire=wire,added=added,successor=legal(f),other_gap=f.action_gaps))
        results.append(dict(index=case['index'],open=True,menu=opened,branches=branches))
        print(case['index'],opened,len(branches),flush=True)
    campaign.write(HERE/'BRANCHES.json',dict(signature=edition.interface_signature().state_sha256,results=results))
if __name__=='__main__':run()
