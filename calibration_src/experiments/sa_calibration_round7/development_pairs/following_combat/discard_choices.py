"""Replay the original three physical choices, both replacements, undo and confirm."""
from . import capture, edition, session


def run():
    seed = 3954898568915420294
    job = capture.campaign.read(capture.HERE / f'{seed}.json')['job']
    actions = capture.campaign.read(capture.HERE / f'NEXT-{seed}.json')['actions'][:282]
    rows = []
    for first in range(3):
        for then in (110, 111, 172, 179):
            engine, game, frame = capture.replay(edition, job, actions)
            original = session.horn.cards(engine)
            copy = engine._source._env.clone()
            assert capture.legal(frame) == [110, 111, 112]
            frame = capture.step(game,frame,110+first)
            assert copy.step(81+first) and tuple(copy.observe()) == engine._raw.raw_base
            assert capture.legal(frame) == [110, 111, 172, 179]
            order = engine._raw.hand_order
            selected = first
            if then in (110, 111):
                selected = order.remaining[then-110]
                assert copy.step(81+first) and copy.step(81+selected)
            else:
                assert copy.step(145 if then == 172 else 81+first)
            frame = capture.step(game,frame,then)
            assert tuple(copy.observe()) == engine._raw.raw_base
            if then == 179:
                assert capture.legal(frame) == [110, 111, 112] and not engine._raw.hand_order.selected
                assert original == session.horn.cards(engine)
            elif then != 172:
                assert engine._raw.hand_order.selected == (selected,) and capture.legal(frame) == [110,111,172,179]
                assert original == session.horn.cards(engine)
            else:
                after = session.horn.cards(engine)
                assert not engine._raw.hand_order.active and after[0] == tuple(original[0][i] for i in order.remaining)
                assert after[1][:-2] == original[1] and after[1][-2] == original[0][selected]
                assert after[1][-1][0] == session.CARDS['SURVIVOR']+1 and after[2:] == original[2:]
                assert capture.legal(frame) and not frame.action_gaps
            rows.append(dict(first=110+first, action=then, original_hand_slot=selected,
                             physical_card=original[0][selected], state_after=frame.page, controls=capture.legal(frame)))
    capture.campaign.write(capture.HERE/'DISCARDS.json',dict(seed=seed,prefix=len(actions),branches=rows))
    return rows

if __name__ == '__main__':
    print(len(run()))
