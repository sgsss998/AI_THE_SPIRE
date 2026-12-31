"""Compare both real pickup orders against the same full-width edition from the registered game start."""
import re
from . import original
from ... import campaign, returned_shop_and_card_identity as edition
from ...background_native.offscreen_probe import RETAIL
from ...event_results.session import deck, relics
from ...shop_range.audit import REL
from ...shop_range.followup import effects
from ...wall.verify import legal
from ..following_combat.capture import replay, step
from ..discovery_mechanics.compare_bowl import norm
from .verify import NATIVE_IDS

REWARDS = {2:'relic', 3:'potion', 4:'gold', 5:'emerald_key', 14:'bowl', 15:'card'}
POTIONS = {item['wire']:item['id'] for item in effects.POOL}

def compare(index, prefix):
    receipt = original.HERE / f'RETAIL_{prefix}{index}.json'
    source = campaign.read(receipt)
    start = campaign.read(original.FAILURES / f'{index}.json')
    job = start['job']
    assert source['source'] == RETAIL and source['status'] == 'settled'
    assert source['source_job'] == job and source['seed'] == job['seed']
    assert source['fixture_sources']['FixtureInventory.java'] == campaign.sha(original.HERE / 'FixtureInventory.java')
    engine, session, frame = replay(edition, job, start['actions'])
    cards = engine._source._backend.CARD_IDS
    checked = []
    for row in source['rows']:
        state = frame.state.vector
        displayed = []
        choices = []
        buttons = []
        for aid in legal(frame):
            if 110 <= aid < 170:
                k = 322 + 6*(aid-110)
                if state[k] == 1:
                    name = cards[int(state[k+1])-1]
                    upgrades = int(state[k+2])
                    choices.append([name,upgrades])
                    # The retail card ID remains Underhanded Strike after its display-name change.
                    display_name = {'Underhanded Strike': 'Sneaky Strike'}.get(name, name)
                    displayed.append(norm(display_name)+'+'*upgrades)
                else:
                    displayed.append(REWARDS[int(state[k])])
                buttons.append(aid)
        physical = [re.sub(r'[^a-z0-9+]', '', name.lower()) if frame.page == 'CARD_REWARD' else name for name in row['options']]
        assert frame.policy_mask == frame.supported_actions and not frame.action_gaps
        assert (frame.page, int(state[3]), displayed, choices) == (row['screen'], row['floor'], physical, row['cards']), (index, prefix, displayed, physical)
        assert list(state[:3]) == [row['hp'],row['max_hp'],row['gold']]
        assert [[cards[c-1],u] for c,u in deck(state)] == row['deck']
        assert [norm(NATIVE_IDS.get(REL[k],REL[k])) for k,_ in relics(state)] == [norm(k) for k in row['relics']]
        assert [POTIONS[k] if k else 'Potion Slot' for k in state[17:17+int(state[16])]] == row['belt']
        selected = row.get('selected')
        checked.append(dict(screen=frame.page, options=row['options'], cards=choices, hp=state[:3], selected=selected))
        if selected is not None:
            pos = int(row['sent'].split()[1])
            assert row['options'][pos] == selected
            frame = step(session, frame, buttons[pos])
    return dict(source=campaign.sha(receipt), observed=checked)

def run():
    cases = {}
    for index in (315, 3260, 2272, 2457, 2572):
        pair = {name: compare(index, prefix) for name,prefix in (('before','BEFORE_'),('after',''))}
        before = next(r for r in pair['before']['observed'] if r['screen']=='CARD_REWARD')
        after = next(r for r in pair['after']['observed'] if r['screen']=='CARD_REWARD')
        assert [c for c,_ in before['cards']] == [c for c,_ in after['cards']]
        if index in (315,3260):
            assert 'bowl' not in before['options'] and 'bowl' in after['options']
        else:
            assert sum(u for _,u in before['cards']) < sum(u for _,u in after['cards'])
        cases[str(index)] = pair
    total = sum(len(info['observed']) for pair in cases.values() for info in pair.values())
    campaign.write(original.HERE/'BOTH_ORDERS.json', dict(signature=edition.interface_signature().state_sha256,
                   original=RETAIL, cases=cases, original_states=total, original_inputs=total-10))
    print(len(cases), total, total-10, flush=True)
if __name__=='__main__':
    run()
