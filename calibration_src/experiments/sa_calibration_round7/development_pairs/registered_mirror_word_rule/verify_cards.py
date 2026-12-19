"""Compare one original purchase per physical card and independent discard controls with the model."""
from collections import Counter
from uuid import UUID

from . import matrix, stream
from ..registered_mirror_presentation import original as visual
from ..registered_shop_acquisitions import mirror_audit

files = matrix.files
EMPTY = ['Potion Slot', False, False]
DISCARDS = {4101: 'Ancient Potion', 4948: 'FairyPotion', 5748: 'Swift Potion'}


def payment(shelf, grid, result, purchase, model):
    """Only the paid relic leaves stock. The other physical entries and prices persist."""
    command, choice = shelf['cmd'].split()
    assert command == 'choose' and shelf['choices'][int(choice)] == "dolly's mirror"
    stock = shelf['shop']
    mirror_slot = model['physical'] - 7
    mirror = stock['relics'][mirror_slot]
    assert mirror['id'] == 'DollysMirror' and mirror['price'] == model['price'] == purchase['price']
    expected = stock['relics'][:mirror_slot] + stock['relics'][mirror_slot+1:]
    assert result['shop'] == dict(stock, relics=expected)
    assert purchase['gold_before'] == shelf['gold'] == model['balance']
    assert purchase['gold_after'] == grid['gold'] == result['gold'] == model['after_gold']
    assert shelf['gold'] - purchase['price'] == grid['gold']
    assert shelf['deck'] == grid['deck'] and shelf['belt'] == grid['belt']
    assert (shelf['hp'], shelf['max_hp']) == (grid['hp'], grid['max_hp']) == (model['hp'], model['maximum'])
    assert grid['relics'] == result['relics'] == shelf['relics'] + [['DollysMirror', -1]]
    assert grid['physical'] == dict(shelf['physical'], gold=grid['gold']) == result['physical']
    assert purchase['misc_before'] == purchase['misc_after']
    assert 'DollysMirror' not in dict(shelf['relics'])


def discard(index, before, after):
    assert before['cmd'] == 'potion discard 0' and before['belt'][0] == [DISCARDS[index], False, True]
    assert 'potion' in before['commands'] and after['belt'] == [EMPTY, *before['belt'][1:]]
    assert [c for c in before['commands'] if c != 'potion'] == after['commands']
    for key in before.keys() - {'belt', 'cmd', 'commands'}:
        assert before[key] == after[key], ('discard changed grid', key)


def random_process(model, purchase, mirror, hp_gain):
    words = model['natural_words']
    assert list(map(int, purchase['before'])) == words and purchase['pitch'] == model['pitch']
    message, predicted = stream.payment(words, len(model['copies']), model['pitch'])
    paid = list(predicted.state()[:2])
    assert paid == list(map(int, purchase['after'])) == model['after_payment'][1:]
    at, end = stream.unbounded(message, paid, bool(hp_gain))
    assert tuple(map(int, mirror['before'])) == at[:2]
    assert tuple(map(int, mirror['acquired'])) == end[:2]
    calls = end[2] - at[2]
    phase = stream.Sequence((*at[:2], 0))
    for _ in range(600):
        phase.next()
    assert phase.state()[:2] == tuple(map(int, mirror['after_copy_queued']))
    assert mirror['after_copy_queued'] == mirror['before_effect_update']
    assert mirror['queued_frame'] == 0 and mirror['gain_frame'] == 30
    expected = {'CardPoofParticle.<init>': 600, 'Soul.setSharedVariables': 4}
    if hp_gain:
        expected.update({'HealVerticalLineEffect.<init>':90, 'HealEffect.<init>':37, 'HealNumberEffect.<init>':3})
    stacks = mirror['stack_trace']
    actual = Counter(next(c for c in stack[1:] if not c.startswith(('RandomXS128', 'MathUtils'))) for stack in stacks)
    assert actual == expected and calls == len(stacks) == sum(expected.values())
    assert Counter(x[0] for x in stacks) == {0:600, 30:calls-600}
    return dict(message=message, speech_calls=at[2], acquisition_calls=calls,
                paid=paid, selecting=list(at[:2]), acquired=list(end[:2]))


def check(path, index, slot, model, seed, drop):
    doc = mirror_audit.read(path)
    assert doc['source'] == mirror_audit.RETAIL and doc['status'] == 'settled' and not doc['error'] and not doc['errors']
    assert doc['seed'] == seed and doc['position'] == model['source'] and doc['slot'] == model['physical']
    assert [r['page'] for r in doc['rows']] == ['SHOP_ROOM', 'SHOP_SCREEN', 'GRID'] + (['GRID'] if drop else []) + ['SHOP_SCREEN']
    shelf, grid = doc['rows'][1:3]
    selected, result = doc['rows'][-2:]
    paid, mirror = doc['purchase'], doc['mirror']
    assert mirror['disabled_effects'] and mirror['fast_mode']
    payment(shelf, grid, result, paid, model)
    if drop:
        discard(index, grid, selected)
    assert selected['belt'] == result['belt'] and selected['cmd'] == f'choose {slot}'
    deck = selected['deck']
    options = selected['shop']['cards']
    assert [[c['id'], c['upgrades'], c['uuid']] for c in options] == deck
    assert len(deck) == len(options) == len(selected['choices']) == mirror['deck_before'] == len(model['copies'])
    assert [[c['card'], c['old'][1]] for c in model['copies']] == [c[:2] for c in deck]
    assert [c['old'] for c in model['copies']] == model['clone_deck']
    assert len({UUID(c[2]) for c in deck}) == len(deck)
    card = options[slot]
    expected = model['copies'][slot]
    assert expected['slot'] == slot
    assert (mirror['uid'], mirror['card']) == (card['uuid'], card['id'])
    assert result['deck'][:-1] == deck
    new_id, upgrades, copy_uuid = result['deck'][-1]
    assert UUID(copy_uuid) not in {UUID(c[2]) for c in deck}
    assert new_id == card['id'] == expected['card']
    held = dict(selected['relics'])
    egg_upgrade = card['upgrades'] == 0 and card['type'] == 'ATTACK' and 'Molten Egg 2' in held
    assert upgrades == expected['new'][1] == card['upgrades'] + int(egg_upgrade)
    hp_gain = 6 if card['type'] == 'CURSE' and 'Darkstone Periapt' in held else 0
    assert mirror['hp'] == result['hp'] == expected['hp'] == selected['hp'] + hp_gain
    assert result['max_hp'] == expected['maximum'] == selected['max_hp'] + hp_gain
    assert result['gold'] == expected['gold']
    return dict(slot=slot, face=new_id, source_uuid=card['uuid'], copy_uuid=copy_uuid,
                old_upgrades=card['upgrades'], new_upgrades=upgrades, hp_gain=hp_gain,
                rng=random_process(model, paid, mirror, hp_gain), original_sha256=files.sha(path))


def run():
    groups = []
    for index, drop_slot in visual.CASES.items():
        position = visual.positions.HERE / f'POSITION_{index}.json'
        path = matrix.original.HERE / f'MODEL_{index}.json'
        model = files.read(path)
        assert files.sha(position) == model['source'] and model['index'] == index
        seed = files.read(position)['job']['seed']
        regular = matrix.HERE / 'all_cards' / str(index)
        expected = [f'TRACE_{index}_{slot}_1_1.json.gz' for slot in range(len(model['copies']))]
        assert {f.name for f in regular.glob('TRACE*.json.gz')} == set(expected)
        cards = [check(regular / name, index, i, model, seed, False) for i, name in enumerate(expected)]
        dropped = None
        if index in DISCARDS:
            dropped = check(matrix.HERE / 'discard' / str(index) / expected[drop_slot], index, drop_slot, model, seed, True)
            unchanged = ('slot', 'face', 'old_upgrades', 'new_upgrades', 'hp_gain', 'rng')
            assert all(dropped[k] == cards[drop_slot][k] for k in unchanged)
            dropped['discarded'] = DISCARDS[index]
        groups.append(dict(index=index, seed=seed, model_sha256=files.sha(path), position_sha256=model['source'],
                           model_signature=model['sig'], price=model['price'], cards=cards, discard=dropped))
    cards = [c for g in groups for c in g['cards']]
    report = dict(game=mirror_audit.RETAIL, physical_cards=len(cards), discard_controls=sum(g['discard'] is not None for g in groups),
                  new_attack_upgrades=sum(c['new_upgrades'] > c['old_upgrades'] for c in cards),
                  curse_heals=sum(bool(c['hp_gain']) for c in cards), groups=groups)
    assert report['physical_cards'] == 87 and report['discard_controls'] == 3
    files.write(matrix.HERE / 'CARD_RESULTS.json', report)
    print({k:v for k,v in report.items() if k != 'groups'}, flush=True)


if __name__ == '__main__':
    run()
