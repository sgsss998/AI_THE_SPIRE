"""Replay each independently operated original branch and compare menus, rewards, inventory and RNG."""
import argparse

from ..following_combat.capture import legal, replay, step
from ..registered_looter_bowl import capture as loot
from . import candidate
from .source import HERE, OLD, campaign


def paired(name):
    route = campaign.read(OLD)
    inp = campaign.read(HERE / 'LIVE_SOURCE.json')
    witness = HERE / f'RETAIL_LIVE_{name}.json'
    retail = campaign.read(witness)
    if retail['fixture_inputs'] != campaign.sha(HERE / 'LIVE_SOURCE.json'):
        raise ValueError('Original branch uses a different pre-kill state')
    for k in ('card', 'treasure', 'potion', 'misc'):
        assert list(map(int, retail['generated'][k])) == inp['post_streams'][k], k
    for k in ('potion_chance', 'rarity'):
        assert retail['generated'][k] == inp['post_streams'][k], k
    e, session, frame = replay(candidate, route['job'], route['actions'])
    cards = e._source._backend.CARD_IDS
    rows = []
    for number, original in enumerate(retail['rows']):
        v, raw = frame.state.vector, e._raw.raw_base
        assert list(v[:4]) == [original[k] for k in ('hp', 'max_hp', 'gold', 'floor')]
        assert [[cards[c-1], u] for c,u in loot.deck(raw)] == [c[:2] for c in original['deck']]
        belt = original['belt']
        assert [loot.POTIONS.get(k, 'Potion Slot') for k in raw[17:17+int(raw[16])]] == [x[0] for x in belt]
        assert [bool(n) for n in v[12:15]] == original['keys']
        entry = dict(index=number, page=frame.page, hp=v[0], gold=v[2], mask=legal(frame))
        rows.append(entry)
        if original['screen'] == 'CHEST':
            assert 'label' not in original and frame.page == 'BOSS_CHEST_ROOM'
            assert original['commands'].count('proceed') == 1 and original['options'] == ['open']
            assert set((110, 171)) <= set(entry['mask'])
            continue
        assert original['screen'] == frame.page and not frame.action_gaps, (name, number, frame.page, frame.action_gaps)
        assert frame.policy_mask == frame.supported_actions
        owner = e._inner.delegate._reward
        choices = [(a, op, slot) for a,(op,slot) in sorted(owner.choices.items()) if 110 <= a < 170]
        rights = {a for a,_,_ in choices}
        for i, (_, usable, discardable) in enumerate(belt):
            if usable:
                rights.add(70+i)
            if discardable:
                rights.add(105+i)
        if frame.page == 'COMBAT_REWARD':
            expected = []
            for _,op,idx in choices:
                if op == 'gold':
                    expected.append(('GOLD', int(owner.rows[idx][1])))
                elif op == 'potion':
                    expected.append(('POTION', loot.POTIONS[int(owner.rows[idx][1])]))
                elif op == 'open':
                    expected.append(('CARD', None))
                else:
                    raise ValueError(op)
            observed = [(r['reward_type'], r.get('gold') if r['reward_type']=='GOLD'
                         else r.get('potion', {}).get('id')) for r in original['rewards']]
            assert expected == observed, (number, expected, observed)
            assert [r[0].lower() for r in expected] == original['options']
            assert 'proceed' in original['commands']
            rights.add(171)
        else:
            assert original['skip'] and not original['bowl']
            offers = [(cards[int(owner.rows[j][1])-1], int(owner.rows[j][2])) for _,op,j in choices if op=='card']
            assert offers == [tuple(c[:2]) for c in original['cards']]
            rights.add(177)
        assert rights == set(entry['mask']), (number, rights, entry['mask'])
        cmd = original['cmd'].split()
        if cmd[0] == 'choose':
            action = choices[int(cmd[1])][0]
        elif cmd[:2] == ['potion', 'use']:
            slot = int(cmd[2])
            assert not belt[slot][1] and 70+slot not in rights
            assert any(error['at'] == number for error in retail['errors'])
            entry.update(original_command=original['cmd'], original_rejected=True)
            continue
        elif cmd[:2] == ['potion','discard']:
            action = 105 + int(cmd[2])
        else:
            action = {'skip':177, 'proceed':171}[cmd[0]]
        entry.update(original_command=original['cmd'], public_action=action)
        frame = step(session, frame, action)
    result = dict(branch=name, edition=candidate.interface_signature().state_sha256, original_sha=campaign.sha(witness),
                  base_signature=inp['signature'], input_sha=campaign.sha(HERE/'LIVE_SOURCE.json'), rows=rows)
    campaign.write(HERE / f'PAIRED_{name}.json', result)
    print(name, len(rows), rows[-1]['page'], flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('branches', nargs='+')
    for branch in parser.parse_args().branches:
        paired(branch)
