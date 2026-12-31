"""Exercise every extra hand and belt action from the four signed multi-casualty games."""
from . import chest
from .. import campaign, complete_ordinary_parties as edition, physical_campaigns as earlier
from ..death_family.verify import to, step
from ..wall.verify import legal
from experiments.ordinary_reward_hooks193.audit import dump, JAR, RETAIL

HERE = campaign.HERE / 'ordinary_pairs'
SAMPLES = campaign.HERE / 'development_pairs' / 'remaining'
COMBAT = (6356892510162581920, 6784335311493172813, 7651877129119108626, 1479678377610447606)
CHEST = 4200261480501200092


def start(edition, seed):
    saved = campaign.read(SAMPLES / f'{seed}.json')
    return to(edition, seed, saved['actions'])


def fighting(seed):
    _, _, old = start(earlier, seed)
    engine, _, frame = start(edition, seed)
    old_menu, menu = legal(old), legal(frame)
    assert frame.state.vector == old.state.vector
    assert set(old_menu) < set(menu) and frame.policy_mask == frame.supported_actions and not frame.action_gaps
    raw = engine._source._current
    bindings = {b.policy_id:b.simulator_id for b in raw.bindings}
    kernel = engine._source._env
    assert set(menu) == set(bindings)
    dead = [i for i in range(5) if frame.state.vector[993+52*i] and not frame.state.vector[994+52*i]]
    assert len(dead) >= 2
    assert not any(a in menu for i in dead for a in (*range(10+10*i,20+10*i), *range(75+5*i,80+5*i)))
    branches = []
    for action in sorted(set(menu)-set(old_menu)):
        eid = bindings[action]
        clone = kernel.clone()
        assert clone.is_valid(eid) and clone.step(eid)
        test, session, initial = start(edition, seed)
        final = step(session, initial, action)
        assert tuple(clone.observe()) == tuple(test._source._current.raw_base)
        assert final.engine_steps == initial.engine_steps+1
        branches.append(dict(action=action, physical=eid, page=final.page, health=final.state.vector[0],
                             belt=list(final.state.vector[17:22])))
    return dict(seed=seed, before=old_menu, after=menu, dead=dead, extra=branches)


def treasure():
    assert campaign.sha(JAR) == RETAIL
    body=dump(('relics.IncenseBurner',))['relics.IncenseBurner']['onEquip()V']
    assert any('ICONST_0' in line for line in body) and any('counter' in line for line in body)
    _, _, old = start(earlier,CHEST)
    assert legal(old) == [111,171]
    branches = []
    for action in (110,111,171):
        e,s,f = start(edition,CHEST)
        assert legal(f) == [110,111,171] and f.policy_mask == f.supported_actions
        v = f.state.vector
        end = step(s,f,action)
        w = end.state.vector
        assert v[:3] == w[:3] and w[14] == int(action==111)
        items = dict(chest.old.core.relics(w))
        assert (items.get(chest.BURNER)==1) == (action==110)
        assert end.page != f.page or 110 not in legal(end)
        branches.append(dict(action=action, blue=w[14], burner=items.get(chest.BURNER),
                             health=w[0],gold=w[2],page=end.page))
    return dict(seed=CHEST, original_build=RETAIL,on_equip=body,old=legal(old),branches=branches)


def main():
    cases = [fighting(seed) for seed in COMBAT]
    box = treasure()
    campaign.write(HERE/'RESULT.json',dict(ordinary=cases,chest=box,edition=edition.__name__))
    print(len(cases),sum(len(row['extra']) for row in cases),len(box['branches']),flush=True)


if __name__=='__main__':
    main()
