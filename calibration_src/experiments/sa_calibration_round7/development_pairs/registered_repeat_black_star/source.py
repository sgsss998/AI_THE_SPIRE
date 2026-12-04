"""Recover a later Black Star victory and prove that its pre/post packets match the earlier registered trace."""
from pathlib import Path
import sys
from ..registered_following_reward_origins import collect
from ..registered_rooms_and_boss_gifts import edition
from ..registered_elite_generation.source import files, chest, loot

HERE = Path(__file__).resolve().parent
CASES = (2285, 4767, 4785)

def capture(index):
    path, = collect.HERE.glob(f'*_{index}.json')
    d = files.read(path)
    assert not d['same_physical_as_old47']
    a, b, moves = d['entry'], d['after'], d['route_actions']
    engine, session, frame = loot.replay(edition, d['job'], moves[:-1])
    assert engine._raw.packet_sha256 == a['physics']
    stats = list(engine._raw.raw_base[:26])
    f = loot.step(session, frame, moves[-1])
    assert f.page == b['page'] == 'REWARD_UNVERIFIED' and engine._raw.packet_sha256 == b['physics']
    spot = a['map_and_burning_xy']
    burning = spot[:2] == spot[2:]
    assert (burning and not stats[13]) == any(r[0] == 5 for r in b['offers'])
    raw = dict(job=d['job'], inputs=moves, old_signature=d['signature'], registered_source=d['registered_source_sha256'],
        reference_module=edition.__name__,reference_signature=edition.interface_signature().state_sha256,
        source_file=files.sha(path),pre=a['physics'],post=b['physics'],before=dict(stats=stats,deck=a['deck'],held=a['held'],
        belt=[None if k=='Potion Slot' else k for k in a['belt']]),streams=dict(a['streams'],relic=a['rng']),
        post_streams=dict(b['streams'],relic=b['rng']),pools={k:a['pools'][k] for k in ('common','uncommon','rare')},
        enemies=[r['id'] for r in a['actors']['rows']], physical=d['undecided'],
        drops=[collect.bell.earlier.paired.native_relic(r[1]) for r in b['offers'] if r[0]==2],burning=burning)
    files.write(HERE / f'INPUT_{index}.json', raw)
    print(index, raw['drops'], flush=True)

if __name__=='__main__':
    for i in map(int,sys.argv[1:]):capture(i)
