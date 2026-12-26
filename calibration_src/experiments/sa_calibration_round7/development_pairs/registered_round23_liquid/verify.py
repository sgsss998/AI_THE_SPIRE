"""Check every physical choice in the original Liquid Memories grid against a new public replay."""
import argparse
import gzip
import json
from copy import deepcopy
from pathlib import Path
from silent_env.runtime import StaleFrameError
from ..following_combat.capture import step
from ..registered_round20_effects.model import horn
from . import compare, original


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def verify(index, report, row, journal):
    path = original.HERE / f'ORIGINAL_{index:02d}.json.gz'
    doc = read(path)
    assert doc['journal'] == journal and doc['prefix'] == 117 and doc['status'] == 'settled'
    assert doc['seed'] == report['seed'] and doc['index'] == index
    engine = compare.edition.make_engine()
    session = compare.edition.make_session(engine)
    frame = session.reset(report['seed'])
    for item in report['rows'][:117]:
        if item['public_action'] is not None:
            frame = step(session, frame, item['public_action'])
    before, after = (doc[tag]['game_state'] for tag in ('before','after'))
    live = dict(row, before=dict(row['before'], raw=doc['before']), aid=110+index, command=f'choose {index}')
    table = compare.menu(live, frame, engine)
    assert table and len(table) == len(row['legal']) == 11
    command, binding = table[110+index]
    target = before['screen_state']['cards'][index]
    assert binding['original_uuid'] == target['uuid']
    # A duplicate identity and a missing command invalidate the whole mapping.
    duplicate = deepcopy(live)
    grid = duplicate['before']['raw']['game_state']['screen_state']['cards']
    grid[0]['uuid'] = grid[1]['uuid']
    assert compare.menu(duplicate, frame, engine) is None
    assert compare.menu(dict(live, legal=row['legal'][:-1]), frame, engine) is None
    b, a = before['combat_state'], after['combat_state']
    for key in ('floor','current_hp','max_hp','gold','potions'):
        assert before[key] == after[key]
    for key in ('player','monsters','draw_pile','exhaust_pile','turn'):
        assert b[key] == a[key]
    uuids = lambda cards: [c['uuid'] for c in cards]
    pos = binding['original_discard']
    assert uuids(a['discard_pile']) == uuids(b['discard_pile'][:pos] + b['discard_pile'][pos+1:])
    assert uuids(a['hand']) == uuids(b['hand']) + [target['uuid']]
    assert a['hand'][-1]['cost'] == min(target['cost'], 0)
    env = engine._source._env
    hand, pile = compare.liquid.objects(env)
    slot = binding['model_discard']
    number = horn.moves(horn.backend(env))
    assert command == 110+slot and pile[slot][1] == binding['model_object']
    end = step(session, frame, command)
    assert end.engine_steps == frame.engine_steps+1 and not end.action_gaps
    h2,p2 = compare.liquid.objects(env)
    wanted = pile[slot]
    assert h2 == hand + ((*wanted[:4], min(0,wanted[4]), *wanted[5:]),)
    assert p2 == pile[:slot] + pile[slot+1:] and number == horn.moves(horn.backend(env))
    try:
        step(session, frame, command)
    except StaleFrameError:
        pass
    else:
        raise AssertionError('The same physical grid could be submitted twice')
    faces = lambda cs: [(c['id'],c['upgrades'],c['cost']) for c in cs]
    model = lambda cs: [(engine._source._backend.CARD_IDS[c[0]-1],c[2],c[4]) for c in cs]
    assert model(h2)==faces(a['hand']) and model(p2)==faces(a['discard_pile'])
    return dict(index=index, command=command, original_uuid=target['uuid'], model_object=wanted[1],
                card=target['id'], upgrades=target['upgrades'], costs=[target['cost'],a['hand'][-1]['cost']],
                original=original.native.previous.campaign.files.sha(path))


def run(indices):
    files = original.native.previous.campaign.files
    file = original.native.archive(23)/'ACTIONS.jsonl'
    row = json.loads(file.read_bytes().splitlines()[117])
    report = read(original.HERE/'originals/23.json.gz')
    assert report['journal_sha256']==files.sha(file)
    out=[verify(i,report,row,report['journal_sha256']) for i in indices]
    if indices==list(range(11)):
        assert len({r['model_object'] for r in out})==11
        files.write(original.HERE/'VERIFIED.json',dict(journal=report['journal_sha256'],edition=compare.edition.interface_signature().state_sha256,
                    compare_source=files.sha(Path(compare.__file__)), checks=out))
    print([(r['index'],r['card'],r['costs']) for r in out],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('indices',nargs='*',type=int)
    run(parser.parse_args().indices or list(range(11)))
