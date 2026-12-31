"""Original and public checks for the first large slime killed before it can split."""
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump, RETAIL
from silent_env.runtime import StaleFrameError
from ..endgame_search.tournament import HERE as SEARCH, read, write, at, step
from ...combat_rewards import split_boss as boss
from . import candidate
from .session import family

HERE = Path(__file__).resolve().parent


def run():
    record = read(SEARCH / 'early_keys/ZERO_PREFIX_GREEN_BLUE_LATEST.json')
    assert not record['end']['legal'] and not record['end']['done']
    ongoing = read(SEARCH / 'early_keys/ZERO_PREFIX_LARGE_SLIME.json')
    assert ongoing['independent_replay'] and ongoing['prior_actions'] is None and 'no replay file' in ongoing['source'] and ongoing['peak'] >= 33
    classes = tuple('monsters.exordium.' + name for name in ('SlimeBoss', 'AcidSlime_L', 'SpikeSlime_L'))
    for methods in dump(classes).values():
        damage = methods['damage(Lcom/megacrit/cardcrawl/cards/DamageInfo;)V']
        guard = next(i for i, line in enumerate(damage) if 'isDying' in line)
        split = next(i for i, line in enumerate(damage) if 'setMove' in line)
        assert guard < split and 'IFNE' in damage[guard + 1]
        assert any('SpawnMonsterAction' in line for line in methods['takeTurn()V'])
    cases = []
    for action in (0, 1, 4, 12, 13, 170):
        engine, session, frame = at(candidate, record['seed'], record['actions'])
        rows = boss.ROWS(frame.state.vector)
        assert [(r[0], r[1], r[2]) for r in rows[:3]] == [
            (boss.CHILDREN[0], 28, 54), (boss.PARENT, 0, 150), (boss.CHILDREN[1], 0, 54)]
        raw = family.r3.ordinary.observer().inspect(engine._source._env)
        assert raw['physical_order'] == [0,-1,2] and [m['targetable'] for m in raw['rows']] == [True,False,False]
        assert [n for n,b in enumerate(frame.supported_actions) if b] == [0,1,4,12,13,170]
        after = step(session, frame, action)
        try:
            step(session, frame, action)
        except StaleFrameError:
            pass
        else:
            raise AssertionError('A consumed battle frame remained legal')
        cases.append(dict(action=action, page=after.page, player_hp=after.state.vector[0],
                          monsters=[r[:7] for r in boss.ROWS(after.state.vector) if r[0]]))
    write(HERE / 'RESULT.json', dict(seed=record['seed'], old_inputs=len(record['actions']), original_jar=RETAIL,
                                    suppressed_targets=[1,2], branches=cases, no_prefix_replay=ongoing['trace']))


if __name__ == '__main__':
    run()
