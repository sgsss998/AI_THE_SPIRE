"""Capture the registered Act Two event before the selection and its original physical deck slots."""
from pathlib import Path
from ..registered_paid_removals import source as paid
from ..registered_wheel_removal.source import current
from ..following_combat.capture import step
from ... import campaign

HERE = Path(__file__).resolve().parent
INDEX = 2069

def run():
    case = paid.case(INDEX)
    engine, session, frame = paid.opening(INDEX)
    a = case['actions'][-1]
    before = current(engine, frame)
    after = current(engine, step(session, frame, a))
    assert before['event'][3] == 7 and a == 110 and after['page'] == 'GRID_UNVERIFIED'
    assert len(before['master']) == 30 and len(after['source_rows']) == 27 and not after['options']
    campaign.write(HERE/'SOURCE.json',dict(job=case['job'],trace=case['source'],input=a,before=before,after=after))
if __name__=='__main__':run()
