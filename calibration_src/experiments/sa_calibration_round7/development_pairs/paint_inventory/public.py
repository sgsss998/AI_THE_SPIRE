"""Audit every registered chest or Wheel War Paint choice even when other controls still fail."""
from . import edition
from .compare import HERE,COHORT
from ... import campaign
from ...event_results.session import deck
from ...shop_range.followup import effects
from ..following_combat.capture import replay,step
from ...wall.verify import legal
def run():
    results=[]
    for source in campaign.read(HERE/'COMPARISON.json')['cases']:
        i=source['index']
        case=campaign.read(COHORT/'cases'/f'{i}.json')
        if case['previous_scene'].split('/')[1] not in ('TREASURE','EVENT'):
            continue
        e,s,f=replay(edition,case['job'],case['actions'])
        aid=110+source['native_slot']
        record=dict(index=i,action=aid,available=f.supported_actions[aid],controls=legal(f),gaps=f.action_gaps)
        if record['available']:
            assert deck(f.state.vector)==tuple(map(tuple,source['ordered_deck']))
            before=f.state.vector;env=e._source._env
            origin=effects.reader().streams(env)[1]
            assert list(origin)==source['rng_before']
            f=step(s,f,aid)
            changes=[pos for pos,(a,b) in enumerate(zip(deck(before),deck(f.state.vector))) if a!=b]
            assert changes==source['retail_upgrades'] and list(effects.reader().streams(env)[1])==source['retail_rng_after']
            record.update(original_positions=changes,next_gaps=f.action_gaps,next_controls=legal(f))
        results.append(record)
        print(i,record['available'],record.get('original_positions'),record['gaps'],flush=True)
    campaign.write(HERE/'PUBLIC.json',dict(signature=edition.interface_signature().state_sha256,results=results))
if __name__=='__main__':run()
