from hashlib import sha256

from experiments.ordinary_reward_hooks193.audit import RETAIL, dump
from . import edition, original, source


def verify_branch(name, generation, signature):
    p = source.HERE
    io = source.io
    file = p / ('ORIGINAL_' + name + '.json')
    recording = io.read(file)
    rows = recording['rows']
    plan = original.PATHS[name]
    assert recording['source'] == io.sha(p / 'GENERATION.json')
    assert recording['native_game'] == RETAIL and recording['errors'] == []
    assert recording['java'] == sha256(original.java().encode()).hexdigest()
    assert recording['peer'] == sha256(original.peer().encode()).hexdigest()
    assert recording['plan'] == plan and [r['label'] for r in rows[:-1]] == plan
    spawn = recording['generated']
    assert (spawn['actor'], spawn['enemy_hp'], spawn['act']) == ('SnakePlant', 0, 2)
    assert recording['event'][0]['cmd'] == 'play 1 0' and recording['event'][0]['enemies'] == ['SnakePlant']
    for stream in ('treasure', 'potion', 'card'):
        assert list(map(int, spawn[stream])) == generation['post'][stream]
    assert all(spawn[k] == generation['post'][k] for k in ('potion_chance', 'rarity'))

    opening, offers, held, final = rows[0], rows[2], rows[4], rows[-1]
    assert opening['options'] == ['gold', 'potion', 'card'] and opening['gold'] == 43
    assert opening['rewards'][0] == {'reward_type': 'GOLD', 'gold': 20}
    assert opening['rewards'][1]['potion']['id'] == 'Fruit Juice'
    assert [card[:2] for card in offers['cards']] == [['All Out Attack', 0], ['Acrobatics', 0], ['Blade Dance', 0]]
    assert offers['skip'] and offers['bowl']
    assert rows[3]['deck'][:-1] == opening['deck'] and rows[3]['deck'][-1][:2] == ['Blade Dance', 0]
    assert rows[3]['deck'][-1][2] not in {card[2] for card in opening['deck']}
    empty = ['Potion Slot', False, False]
    fruit = ['Fruit Juice', True, True]
    assert rows[3]['belt'] == [empty, empty] and rows[3]['options'] == ['potion']
    assert held['options'] == [] and held['belt'] == [fruit, empty] and (held['hp'], held['max_hp']) == (73, 91)
    assert all(row['gold'] == 63 for row in rows[1:])
    assert all(row['deck'] == rows[3]['deck'] for row in rows[3:])
    assert all((row['keys'], row['relics'], row['floor']) == (opening['keys'], opening['relics'], 27) for row in rows)
    assert (final['hp'], final['max_hp']) == ((78, 96) if name == 'drink' else (73, 91))
    assert final['screen'] == 'MAP' and final['belt'] == ([fruit, empty] if name == 'carry' else [empty, empty])

    paired = io.read(p / ('PAIRED_' + name + '.json'))
    assert paired['source'] == io.sha(file) and paired['signature'] == signature
    assert len(paired['rows']) == len(rows)
    assert paired['rows'][4]['controls'] == [70, 105, 171]
    return dict(branch=name, states=len(rows), source=io.sha(file), pairing=io.sha(p / ('PAIRED_' + name + '.json')),
                hp=final['hp'], max_hp=final['max_hp'], gold=final['gold'], belt=final['belt'])


def run():
    p = source.HERE
    io = source.io
    case = io.read(p / 'CASE.json')
    generation = io.read(p / 'GENERATION.json')
    parent = source.parent.HERE
    assert case['parent'] == source.edition.interface_signature().state_sha256
    assert case['archive'] == generation['route_sha'] == io.sha(parent / 'ROUTE.json.gz')
    assert case['prior'] == io.sha(parent / 'REMAINING_REWARD.json')
    sig = edition.interface_signature().state_sha256
    branches = [verify_branch(name, generation, sig) for name in original.PATHS]
    assert sum(b['states'] for b in branches) == 20
    nat = io.read(p / 'NATURAL.json')
    locked = io.read(p / 'LOCKED.json')
    negatives = io.read(p / 'NEGATIVE.json')
    assert nat['signature'] == locked['signature'] == negatives['signature'] == sig
    assert nat['registered'] == io.sha(p / 'CASE.json') and nat['archive'] == io.sha(p / 'ROUTE.json.gz')
    assert [nat[k] for k in ('actions', 'floor', 'cause', 'gaps', 'first_partial', 'first_strategy_choice_change')] == [507, 33, 'loss', 0, None, None]
    assert nat['repeat']['matched'] and len(set(negatives['cases'])) == 17
    assert [locked[k] for k in ('state_comparisons', 'old_inputs', 'observation', 'ending_floor', 'ending_hp')] == [508, 507, 3652, 33, 0]
    assert locked['parent'] == case['parent'] and locked['seed'] == case['job']['seed']
    assert len(locked['changes']) == 1
    delta = locked['changes'][0]
    assert [delta[k] for k in ('after', 'old', 'new', 'new_gap')] == [357, [105, 171], [70, 105, 171], []]
    methods = dump(('potions.FruitJuice',))['potions.FruitJuice']
    refs = {'use(Lcom/megacrit/cardcrawl/core/AbstractCreature;)V': 'increaseMaxHp', 'getPotency(I)I': 'ICONST_5', 'canUse()Z': 'WeMeetAgain'}
    evidence = {}
    for method, token in refs.items():
        assert any(token in instruction for instruction in methods[method])
        evidence[method] = dict(sha256=sha256('\n'.join(methods[method]).encode()).hexdigest(), instructions=methods[method])
    summary = dict(signature=sig, parent=case['parent'], game=RETAIL, branches=branches, methods=evidence, negatives=negatives['cases'],
                   native_states=20, natural=nat, locked=locked)
    io.write(p / 'VERIFIED.json', summary)
    return summary


if __name__ == '__main__':
    run()
