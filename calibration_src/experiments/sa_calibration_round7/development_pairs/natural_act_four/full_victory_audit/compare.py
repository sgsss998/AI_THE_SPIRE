"""Audit the entire ordinary run against raw, unaltered frames of the retail executable."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import sys

from .. import arena, cultist_blast, native_board_checks, native_detail
from ....deep_state.natural import run as natural

HERE = Path(__file__).resolve().parent
SEED = 991784430


def raw_frames(single_process=False):
    segments = [('uninterrupted', 0, 838)] if single_process else [
        ('heart-full', 0, 731), ('continued-from-f50', 731, 764), ('act-four-door', 764, 838)
    ]
    for tag, start, end in segments:
        with gzip.open(arena.HERE / f'original-inputs-{SEED}-{tag}.jsonl.raw.gz', 'rt') as stream:
            for line in stream:
                record = json.loads(line)
                if start <= record['step'] < end:
                    yield tag, record['step'], record['source']['game_state']


def compare(single_process=False):
    route_path = arena.HERE / 'ACT4_FURTHEST.json'
    route = json.loads(route_path.read_bytes())
    engine = cultist_blast.make_engine()
    session = cultist_blast.make_session(engine)
    frame = session.reset(SEED, ascension=20, final_act=True)
    step = 0
    counts = Counter()
    screens = Counter()
    differences = []
    pending = []
    errors = []
    by_key = {}
    indexed = set()
    for tag, index, game in raw_frames(single_process):
        while step < index:
            frame = natural.step(session, frame, route['actions'][step])
            step += 1
        indexed.add(index)
        screens[game['screen_type']] += 1
        try:
            tests = native_detail.receipt(engine, frame, game)
            tests.update(native_board_checks.checks(engine, frame, game))
        except (KeyError, AssertionError, IndexError, TypeError, ValueError) as err:
            errors.append(dict(tag=tag, step=index, floor=game['floor'], screen=game['screen_type'], reason=repr(err)))
            continue
        for key, (actual, expected) in tests.items():
            counts[key] += 1
            if actual == expected:
                continue
            point = dict(tag=tag, step=index, floor=game['floor'], screen=game['screen_type'], page=frame.page, field=key, original=actual, model=expected)
            if key == 'incoming':
                actors = game['combat_state']['monsters']
                if len(actual) == len(expected) == len(actors) and all(a == b or m['intent'] == 'DEBUG' and m.get('move_adjusted_damage') == -1 for a, b, m in zip(actual, expected, actors, strict=True)):
                    pending.append(point)
                    continue
            differences.append(point)
            by_key.setdefault(key, point)
    assert indexed == set(range(838))
    result = dict(ordinary_seed=SEED, route_sha256=hashlib.sha256(route_path.read_bytes()).hexdigest(), single_process=single_process,
                  decision_indices=len(indexed), physical_frames=sum(screens.values()), screen_counts=dict(screens),
                  total=sum(counts.values()), tested_groups=dict(counts), mismatch_count=len(differences),
                  first=by_key, differences=differences, pending_original_hud=pending, decode_errors=errors)
    report_name = 'DIRECT.json' if single_process else 'SEGMENTS.json'
    (HERE / report_name).write_text(json.dumps(result, indent=2)+'\n')
    print(result['total'], dict(Counter(x['field'] for x in differences)), len(errors), len(pending), flush=True)


if __name__ == '__main__':
    compare('--single-process' in sys.argv)
