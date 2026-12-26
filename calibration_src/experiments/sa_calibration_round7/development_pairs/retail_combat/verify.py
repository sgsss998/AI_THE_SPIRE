"""Replay displayed draw-pile instances and Slime Boss targets from registered process words."""
from ... import campaign, settled_process_branches as base
from ...wall.verify import legal, step
from ...draw_attack import session as weapon
from . import attack_grid, retained_split

SOURCE = campaign.HERE / 'development_pairs' / 'courier-stops-200'
HERE = SOURCE.parent / 'retail_combat'
GRID = 4963285894029671703
SPLIT = 8364314038295134292


def replay(case, actions, *, repair=True):
    process = case['process_rng']
    engine = base.make_engine(process_words=process['initial_words'], purchase_sound=process['shop_pitch'])
    session = base.make_session(engine)
    if repair:
        session = attack_grid.attach(retained_split.attach(session))
    frame = session.reset(case['seed'])
    for action in actions:
        frame = step(session, frame, action)
    return engine, session, frame


def check(case, line):
    engine, _, restored = replay(case, line)
    _, _, old = replay(case, line, repair=False)
    controls = legal(restored)
    print(case['seed'], len(line), restored.page, controls, old.action_gaps,flush=True)
    assert controls and not restored.action_gaps and not legal(old)
    rows = []
    for action in controls:
        engine, session, before = replay(case,line)
        raw = engine._raw
        core = engine._source._env
        if case['seed'] == GRID:
            slots=engine._r7_skill_grid[2]
            index=action-110
            eid=81+index
            cards=weapon.skills.previous.cards(engine)
            picked=cards[2][slots[index]]
        else:
            eid=next(b.simulator_id for b in raw.bindings if b.policy_id==action)
        clone=core.clone()
        assert clone.is_valid(eid) and clone.step(eid)
        frame=step(session,before,action)
        assert tuple(clone.observe()) == engine._raw.raw_base, (action,eid)
        record=dict(action=action,backing=eid,next_page=frame.page,next_actions=legal(frame))
        if case['seed'] == GRID:
            after=weapon.skills.previous.cards(engine)
            assert after[0]==cards[0]+(picked,) and after[2]==cards[2][:slots[index]]+cards[2][slots[index]+1:]
            record.update(instance=picked,draw_position=slots[index])
        rows.append(record)
    return dict(seed=case['seed'],prefix=len(line),process_rng=case['process_rng'],old=old.action_gaps,controls=controls,branches=rows)


def run():
    results=[]
    for seed in (GRID,SPLIT):
        case=campaign.read(SOURCE/f'{seed}.json')
        results.append(check(case,case['actions']))
    case=campaign.read(SOURCE/f'{SPLIT}.json')
    prefix=case['actions'][:-2]
    for edits in ([172],[110,172],[111,179,112,172]):
        engine, session, frame=replay(case,prefix+edits)
        print('retain',edits,legal(frame),flush=True)
        assert legal(frame) and not frame.action_gaps
        rows=retained_split.boss.ROWS(frame.state.vector)
        assert rows[1][0]==retained_split.boss.PARENT and rows[0][1:3]==rows[2][1:3]==(70,70)
        results.append(dict(seed=SPLIT,alternate=edits,controls=legal(frame)))
    campaign.write(HERE/'RESULT.json',dict(edition=base.__name__,results=results))


if __name__=='__main__':
    run()
