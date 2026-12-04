"""Locate the first unresolved decision in the two elite paths, including the underlying reward rows."""
import json
from . import retained
from ..v77 import failures
from ..following_combat.capture import replay, step
from ... import campaign, returned_shop_and_card_identity as edition
from ..v77 import campaign as runner
from ...wall.verify import legal

def run(index):
    previous = campaign.read(retained.HERE / f'REPLAY_{index}.json')
    job = previous['job']
    _, text = runner.worker(job, edition.__name__, 2000)
    row = json.loads(text)
    assert row['trace_sha256'] == previous['after']['trace'] and row['determinism']['matched']
    first = row['first_partial']['step']
    engine, session, frame = replay(edition, job, row['actions'][:first-1])
    before = failures.capture(engine._raw)
    frame = step(session, frame, row['actions'][first-1])
    assert frame.page == row['first_partial']['after']['page'] and frame.action_gaps
    after = failures.capture(engine._raw)
    owner = engine._inner.delegate._reward
    report = dict(version=edition.interface_signature().state_sha256,job=job,
        step=first, actions=row['actions'][:first], before=before, after=after,
        page=frame.page, gaps=frame.action_gaps, exposed=legal(frame), controller=type(owner).__name__,
        choice_rows=[dict(slot=c['slot'], kind=c['kind_name'], parameters=list(c['parameters']),
                         legal=c['legal'], ref=dict(c['source_ref'])) for c in engine._raw.choice_metadata.get('choices',())])
    campaign.write(retained.HERE / f'UNRESOLVED_{index}.json',report)
    print(index,after['floor'],after['relics'],after['belt'],after['rows'],report['controller'],flush=True)
if __name__ == '__main__':
    run(315)
    run(3260)
