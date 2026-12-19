"""Physical current-edition frames from the original fixed discovery cohort."""
from pathlib import Path
from ... import campaign, process_boss_and_rewards as base
from ...development_pairs.reward_recheck import survey
from ...wall.verify import step, legal
from ...shop_range.followup import effects

HERE = Path(__file__).resolve().parent
SEEDS = (2000029, 1000045, 4000025)


def routes():
    return [r for r in campaign.read(survey.HERE / 'ROUTES.json') if r['seed'] in SEEDS]


def at(route, edition=base, index=None):
    engine, owner, frame = survey.session(route['process'], route['seed'], edition)
    for action in route['actions'][:index]:
        frame = step(owner, frame, action)
    return engine, owner, frame


if __name__ == '__main__':
    record = []
    for seed in SEEDS:
        cases = [row for row in routes() if row['seed'] == seed]
        engine, owner, f = at(cases[0], index=0)
        initial = min(r['index'] for r in cases)
        for i, action in enumerate(cases[-1]['actions'] + [None]):
            if i >= initial or (seed == 2000029 and i == 184):
                record.append(dict(seed=seed,index=i,public=survey.observe(engine,f),rng=effects.reader().streams(engine._source._env)[0],next_action=action))
            if action is not None:
                f = step(owner,f,action)
    campaign.write(HERE/'BASELINE.json',record)
    for row in record:
        print(row['seed'],row['index'],row['public']['page'],row['public']['legal'],row['rng'])
