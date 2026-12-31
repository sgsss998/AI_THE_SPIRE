"""Locate the registered #2076 lethal card and capture both physical decision states."""
import gzip
import json
from pathlib import Path
from ..registered_unified_candidate import edition
from ..registered_choice_and_queue import campaign as previous
from ..registered_three_shapes import source
from ..registered_three_shapes.position import read as moves
from ..following_combat.capture import replay,step
from ... import campaign

HERE = Path(__file__).resolve().parent

def inputs():
    metadata = campaign.read(previous.HERE / 'CAUSAL.json')
    case = next(r for r in metadata['rows'] if r['index'] == 2076)
    path = previous.HERE / 'routes' / metadata['signature'] / '2076.json.gz'
    assert campaign.sha(path) == case['sha256']
    record = json.loads(gzip.decompress(path.read_bytes()))
    return record['job'], record['row']['actions']

def snapshot(engine, frame):
    return dict(source.snapshot(engine, frame), hidden=moves(engine))

def run():
    job, actions = inputs()
    engine, session, frame = replay(edition, job, actions[:-1])
    before = snapshot(engine, frame)
    after = snapshot(engine, step(session, frame, actions[-1]))
    assert len(actions) == 197 and actions[-1] == 30 and before['stats'][3] == 13
    assert after['gaps'] == ('death_boundary_unknown',)
    campaign.write(HERE / 'CASE.json', dict(job=job, edition=edition.interface_signature().state_sha256,
                   boundary=len(actions), action=actions[-1], before=before, after=after))

if __name__=='__main__':
    run()
