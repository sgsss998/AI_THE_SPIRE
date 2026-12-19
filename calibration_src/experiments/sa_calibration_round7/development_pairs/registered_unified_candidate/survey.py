"""Recreate the first recorded gap in the registered cohort and capture the inputs for original-game checks."""
import argparse
import gzip
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..following_combat.capture import legal, replay, step
from ..registered_looter_bowl import capture as loot
from ...death_family import session as combat
from . import campaign, edition
from .batch import write_atomic


def fingerprint(engine, frame):
    raw = engine._raw
    v = raw.raw_base
    choices = raw.choice_metadata
    actors = []
    if v[7]:
        actors = combat.r3.ordinary.observer().inspect(engine._source._env)['rows']
    return dict(page=frame.page, floor=int(v[3]), hp=int(v[0]), gold=int(v[2]),
                steps=frame.engine_steps, legal=legal(frame), gaps=list(frame.action_gaps),
                packet=raw.packet_sha256, belt=[loot.POTIONS.get(n) for n in v[17:17+int(v[16])]],
                relics=[[loot.REL[k], n] for k,n in loot.relics(v)],
                task=(choices.get('selection') or {}).get('task_name'), enemies=actors,
                choices=[dict(kind=x.get('kind_name'), parameters=list(x.get('parameters', [])),
                              legal=x.get('legal'), card=(x.get('card_identity') or {}).get('native_id'))
                         for x in choices.get('choices', [])])


def probe(task):
    route, dest, digest, sig = task
    if campaign.files.sha(route) != digest:
        raise ValueError(f'Invalid source route {route}')
    with gzip.open(route, 'rt') as stream:
        data = json.load(stream)
    ident, row = data['identity'], data['row']
    if ident['signature'] != sig or edition.interface_signature().state_sha256 != sig:
        raise ValueError('Wrong version')
    issue = min((event for event in (row['first_partial'], row['first_semantic']) if event),
                key=lambda x:x['step'])
    index, boundary = ident['job']['index'], issue['step']
    path = dest / f'{index:04}.json'
    if path.is_file():
        record = json.loads(path.read_bytes())
        if record['route'] != digest or record['signature'] != sig or record['index'] != index:
            raise ValueError(f'Mismatched checkpoint: {index}')
        return record['after']['page']
    if boundary < 1 or boundary > len(row['actions']):
        raise ValueError(f'Expected a transition recorded after a policy choice: {index}, {boundary}')
    e, s, f = replay(edition, ident['job'], row['actions'][:boundary-1])
    before = fingerprint(e, f)
    action = row['actions'][boundary-1]
    after = fingerprint(e, step(s, f, action))
    for key, actual in [('before', before), ('after', after)]:
        wanted = issue[key]
        if (actual['page'], actual['legal'], actual['hp'], actual['floor'], actual['steps']) != (
            wanted['page'], wanted['legal'], wanted['hp'], wanted['floor'], wanted['engine_steps']):
            raise ValueError(f'Boundary changed: {index} step {boundary} {key}')
    record = dict(index=index, job=ident['job'], signature=sig, route=digest, step=boundary,
                  action=action, before=before, after=after)
    write_atomic(path, (json.dumps(record, indent=2)+'\n').encode())
    return after['page']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('result', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--limit',type=int)
    args=parser.parse_args()
    result=campaign.files.read(args.result)
    if args.workers < 1 or (args.limit is not None and args.limit < 1):
        parser.error('Positive limit and worker count required')
    selected=[]
    for e in result['rows']:
        if not ({'semantic','incomplete'} & set(e['flags'])):
            continue
        selected.append((args.result.parent/'routes'/f"{e['index']:04}.json.gz",
                         args.output/result['signature'],e['record'],result['signature']))
    counts=Counter()
    with ProcessPoolExecutor(args.workers) as pool:
        for i, page in enumerate(pool.map(probe, selected[:args.limit], chunksize=1),1):
            counts[page]+=1
            if i%25==0:
                print(i,flush=True)
    print(dict(counts),flush=True)


if __name__=='__main__':
    main()
