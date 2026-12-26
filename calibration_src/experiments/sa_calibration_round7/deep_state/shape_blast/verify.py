"""Replay the natural explosion and poison transitions and check the original power."""
from pathlib import Path
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import RETAIL, dump
from ..endgame_search.tournament import HERE as SEARCH, at, read, step, write
from . import candidate, session

HERE = Path(__file__).resolve().parent

def run():
    power = 'powers.CorpseExplosionPower'
    ops = dump((power,))[power]['onDeath()V']
    for part in ('areMonstersBasicallyDead', 'currentHealth', 'maxHealth', '.amount:', 'IMUL', 'DamageAllEnemiesAction', 'DamageType.THORNS'):
        assert any(part in line for line in ops), part
    route = read(SEARCH / 'health/after-blast-poison-f39.json')
    actions = route['actions']
    engine, game, frame = at(candidate, route['seed'], actions[:833])
    groups = []
    observed = {}
    for i in range(833, 845):
        rows = session.family.r3.ordinary.rows(frame.state.vector)[:3]
        observed[i] = [(int(r[1]), int(r[3])) for r in rows]
        if i in (834, 842):
            expected = [1, 2] if i == 834 else [2]
            legal = [j for j, ok in enumerate(frame.supported_actions) if ok]
            targets = sorted({(a-10)//10 for a in legal if 10 <= a < 60})
            assert list(frame.supported_actions) == list(frame.policy_mask) and targets == expected
            groups.append(dict(step=i, legal=legal, physical_targets=targets, health_block=observed[i]))
        frame = step(game, frame, actions[i])
        assert frame.state.vector[12:15] == (1, 1, 1)
    assert observed[833] == [(7, 0), (49, 0), (20, 66)]
    assert observed[834] == [(0, 0), (14, 0), (20, 31)]
    assert observed[841] == [(0, 0), (3, 0), (20, 28)]
    assert observed[842] == [(0, 0), (0, 0), (20, 40)]
    write(HERE / 'RESULT.json', dict(retail=RETAIL, seed=route['seed'], prefix=833,
           moves=actions[833:845], frames=groups, original_on_death=ops,
           public_route='deep_state/endgame_search/health/after-blast-poison-f39.json',
           module_sha256=sha256((HERE / 'session.py').read_bytes()).hexdigest()))

if __name__ == '__main__':
    run()
