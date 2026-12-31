"""Retain the live pre-command shuffle state when a partial draw pile can be exhausted."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ..death_survey import discard

def requires_shuffle(frame, action, cards):
    hand, _, draw, *_ = cards
    if not 0 <= action < 60 or action % 10 >= len(hand):
        return False
    card = hand[action % 10]
    if action < 10 and card[0] == discard.ACRO:
        draws = 4 if card[2] else 3
    elif 10 <= action < 60 and card[0] == discard.THROW:
        draws = 1
    else:
        return False
    return len(draw) < min(draws, 11 - len(hand))

def verified_start(engine, before, after, raw, old, new, action, first, last, previous, report=None):
    if requires_shuffle(before, action, old):
        if first is None:
            if previous is None or previous[0] is not before:
                return False
            first = previous[1]
        if first is None:
            return False
        last = discard.horn_shuffle.stream(engine._source._env)
        if last is None:
            return False
        ok = discard.start(engine, before, after, raw, old, new, action, first, last)
        if report is not None:
            report(dict(engine_step=after.engine_steps, floor=after.state.vector[3], action=action,
                        draw_before=len(old[2]), discard_before=len(old[1]), hand_before=len(old[0]),
                        source=old[0][action%10], before_words=list(first), after_words=list(last), verified=ok,
                        prior_cards=old, resulting_cards=new))
        return ok
    return discard.start(engine, before, after, raw, old, new, action, first, last)

def attach(owner, report=None):
    pages = discard.decision_pages(owner)
    previous = None

    def start(*args):
        return verified_start(*args, previous, report)

    _local_dependencies(discard.attach, start=start)(owner)
    installed = pages._publish

    def publish(frame):
        nonlocal previous
        result = installed(frame)
        previous = None
        v = frame.state.vector
        if (not frame.done and frame.page == 'DELEGATED' and v[5:8] == (20, 9, 1)
                and 0 < v[904] < 4 and v[993] in discard.ORDINARY
                and any(v[1253 + 6 * i] == discard.ACRO for i in range(10))):
            previous = (frame, discard.horn_shuffle.stream(pages._backing._source._env))
        return result

    pages._publish = publish
    return owner
