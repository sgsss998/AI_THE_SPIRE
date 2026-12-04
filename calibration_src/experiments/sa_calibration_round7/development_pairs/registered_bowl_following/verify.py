"""Recheck independent original branches and their matching simulator observations."""
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import RETAIL
from . import capture, edition, retail

BRANCHES = {1096: ('card', 'bowl', 'pass'), 2499: ('card', 'take1', 'take2', 'bowl', 'pass')}

def verify_branch(index, branch):
    folder = capture.HERE
    read, digest = capture.campaign.read, capture.campaign.sha
    source = folder / f'ORIGINAL_{index}_{branch}.json'
    receipt = read(source)
    pair = read(folder / f'PAIRED_{index}_{branch}.json')
    gen = read(folder / f'GENERATE_{index}.json')
    assert gen['route'] == digest(folder / f'CASE_{index}.json')
    assert receipt['status'] == 'settled' and receipt['original_jar'] == RETAIL
    assert receipt['source'] == digest(folder / f'GENERATE_{index}.json')
    boss = index == 1096
    expected_enemies = ['TheGuardian'] if boss else ['FungiBeast', 'FungiBeast']
    assert receipt['event'][0]['enemies'] == expected_enemies
    assert receipt['peer'] == sha256(retail.peer_text(boss).encode()).hexdigest()
    assert receipt['fixture_sources']['ReturnedPurse.java'] == sha256(retail.java_text(boss).encode()).hexdigest()
    assert pair['original'] == digest(source) and pair['signature'] == edition.interface_signature().state_sha256
    for stream in ('card', 'potion', 'treasure'):
        assert list(map(int, receipt['generated'][stream])) == gen['post'][stream]
    rows = receipt['rows']
    assert len(rows) == len(pair['rows'])
    start, end = rows[0], rows[-1]
    received = 73 if boss else 18
    assert start['rewards'][0] == {'reward_type': 'GOLD', 'gold': received}
    assert end['gold'] - start['gold'] == (0 if boss and branch == 'pass' else received)
    for field in ('hp', 'max_hp'):
        assert end[field] - start[field] == 2 * int(branch == 'bowl')
    if branch in ('card', 'take1', 'take2'):
        reward = next(r for r in rows if r['screen'] == 'CARD_REWARD')['cards']
        slot = {'card': 0, 'take1': 1, 'take2': 2}[branch]
        assert end['deck'][:-1] == start['deck'] and end['deck'][-1][:2] == reward[slot][:2]
        assert end['deck'][-1][2] not in {card[2] for card in start['deck']}
    else:
        assert end['deck'] == start['deck']
    if not boss:
        potion = start['rewards'][1]['potion']
        assert potion['id'] == 'Explosive Potion' and potion['can_discard'] and not potion['can_use']
        assert len(receipt['errors']) == sum(r.get('label') == 'try0' for r in rows)
    return len(rows)

def run():
    read, digest = capture.campaign.read, capture.campaign.sha
    folder = capture.HERE
    positions = sum(verify_branch(i, b) for i, branches in BRANCHES.items() for b in branches)
    natural = [read(folder / f'NATURAL_{i}.json') for i in BRANCHES]
    for r in natural:
        assert r['archive'] == digest(folder / ('ROUTE_%d.json.gz' % r['index']))
        assert r['signature'] == edition.interface_signature().state_sha256 and r['incomplete'] == 0
        assert r['actions'] > r['old_step']
    assert [(r['floor'],r['outcome']) for r in natural] == [(20,'unsupported'),(10,'loss')]
    negatives = read(folder / 'NEGATIVE.json')
    assert negatives['signature'] == edition.interface_signature().state_sha256
    assert len(set(negatives['controls'])) == 10
    capture.campaign.write(folder / 'RESULTS.json', dict(signature=negatives['signature'], retail=RETAIL,
        original_runs=sum(map(len, BRANCHES.values())), positions=positions, negative=negatives['controls'], natural=natural))

if __name__ == '__main__':
    run()
