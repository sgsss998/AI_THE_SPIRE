"""Two seeded original-game openings with the natural wallet, starting deck and reward code."""
from pathlib import Path
import re
import sys

from experiments.common_relic193 import native as fixtures
from experiments.neow_direct_frontier193 import fixture
from experiments.runtime_death_boundary import live
from native_fixture_control import step_fixture
from native_pilot import bind, libraries, read

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = {
    'damage': ('compact_fixture_opening_paid_gold_seed3', 'opening_damage_for_250', '3', 3),
    'maxhp': ('compact_fixture_opening_paid_gold_seed105', 'opening_maxhp_for_250', '30', 105),
}
EXPECTED = {'damage': (44, 66, 349), 'maxhp': (59, 60, 349)}


def stage():
    fixtures.HERE, fixtures.CASES = HERE, CASES
    fixtures.stage()


def run(kind):
    name, _, _, seed = CASES[kind]
    dest = ROOT / 'native_runtime' / name
    fixture.CASES = CASES
    sys.path.insert(0, str(fixtures.base.PARENT))
    from experiments.neow_direct_frontier193 import control
    control.case = fixture.case

    def drive():
        transport_type, _, _, load, *_ = libraries(dest)
        t, bridge, log, _ = bind(dest, transport_type)
        control.start(kind, True, dest, t, bridge, log, load)
        for index, aid in enumerate((110, 112, 110)):
            before = t.read_current()
            g = before.raw['game_state']
            assert (g['seed'], g['ascension_level'], g['floor'], g['class']) == (seed, 20, 0, 'THE_SILENT')
            assert g['screen_type'] == 'EVENT' and g['screen_state']['event_id'] == 'Neow Event'
            if index == 0:
                assert g['choice_list'] == ['talk']
            elif index == 1:
                title = g['choice_list'][2].lower()
                numbers = set(re.findall(r'\d+', title))
                assert len(g['choice_list']) == 4 and 'gold' in title and '250' in numbers, title
                assert ('15' if kind == 'damage' else '6') in numbers, title
            else:
                assert g['choice_list'] == ['leave']
            step_fixture(dest, t, bridge, log, load, aid, expected_snapshot=(before.session, before.sequence, before.raw_hash))
        assert t.read_current().raw['game_state']['screen_type'] == 'MAP'
        assert not read(bridge/'status.json')['pending'] and not read(bridge/'status.json')['quarantine']

    live.ID, live.DEST, live.drive = name, dest, drive
    live.run()


if __name__ == '__main__':
    if sys.argv[1] == 'stage':
        stage()
    elif sys.argv[1] == 'run-both':
        for case in CASES:
            run(case)
    else:
        run(sys.argv[1])
