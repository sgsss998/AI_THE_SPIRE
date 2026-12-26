"""Replay job 2069 and retain the actual physical list at the first rejected end-turn."""
from pathlib import Path
import gzip
import json

from ..registered_three_shapes import edition, source, position
from tempfile import TemporaryDirectory
from ..gremlin_second_summon.position import build, HERE as RNG
from ..following_combat.capture import replay, step, legal
from ...death_family import session as family

HERE = Path(__file__).resolve().parent

def run():
    path = source.HERE / 'ROUTE.json.gz'
    register = source.campaign.read(source.HERE / 'NATURAL.json')
    assert source.campaign.sha(path) == register['archive']
    route = json.loads(gzip.decompress(path.read_bytes()))
    job = source.campaign.read(source.HERE / 'CASE.json')['job']
    assert job['seed'] == route['seed'] and job['index'] == 2069 and len(route['actions']) == 627
    engine, session, frame = replay(edition, job, [])
    with TemporaryDirectory() as tmp:
        hp = build(tmp, RNG / "rng.cpp", "_r7_leader_rng")
    records = []
    for number, action in enumerate(route['actions'], 1):
        if frame.state.vector[3] == 40 and frame.state.vector[7]:
            wire = family.r3.ordinary.observer().inspect(engine._source._env)
            if wire.get('in_battle'):
                records.append(dict(step=number, action=action, physical_order=wire['physical_order'],
                    objects=wire['rows'], moves=position.read(engine)['rows'], turn=wire['turn']))
        if number == 627:
            assert action == 170
            before = source.snapshot(engine,frame)
            words = position.read(engine)
            words.update(hp.read(engine._source._env))
            menu = legal(frame)
        frame = step(session,frame,action)
    after = source.snapshot(engine,frame)
    next_words = position.read(engine)
    next_words.update(hp.read(engine._source._env))
    assert tuple(frame.action_gaps) == ('reptomancer_retired_history_unverified',)
    source.campaign.write(HERE / 'CASE_2069.json',dict(job=job, candidate=register['signature'], route=register['archive'],
        before=before, before_moves=words, before_menu=menu, last_action=action, after=after, after_moves=next_words,
        physical_history=records))
    print([(a['step'],a['physical_order']) for a in records if a['action']==170])
    print('after',after['rows']['physical_order'],after['rows']['rows'])
if __name__=='__main__':
    run()
