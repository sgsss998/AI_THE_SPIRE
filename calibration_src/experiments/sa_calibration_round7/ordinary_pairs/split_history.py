"""Retain the physical combat before and after a failing mixed-strategy decision."""
from .. import campaign, verified_wheel_and_fish as edition
from ..death_family.verify import to, step
from .boundaries import physical

SEEDS = (7585157208640538230, 6694015129138456948, 3954898568915420294,
         983492775465905875, 5051018408248940847, 1272760281086782733)

def run():
    for seed in SEEDS:
        source = campaign.HERE / 'development_pairs' / 'remaining-v67' / f'{seed}.json'
        row = campaign.read(source)
        actions = row['actions']
        count = min(24, len(actions))
        engine, session, frame = to(edition, seed, actions[:-count])
        states = [physical(engine, frame)]
        for action in actions[-count:]:
            frame = step(session, frame, action)
            states.append(physical(engine, frame))
        campaign.write(campaign.HERE / 'ordinary_pairs' / 'observed-v68' / f'{seed}.json',
                       dict(seed=seed, source=campaign.sha(source), edition=edition.__name__,
                            offset=len(actions)-count, actions=actions[-count:], states=states))
        print(seed,frame.page,frame.action_gaps,flush=True)

if __name__ == '__main__':
    run()
