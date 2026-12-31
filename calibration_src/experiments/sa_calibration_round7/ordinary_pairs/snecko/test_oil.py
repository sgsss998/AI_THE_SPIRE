"""Seed-15 original observations and repeatable legal branches of the public model interface."""
import gzip
import json
import unittest
from dataclasses import replace
from hashlib import sha256

from silent_env.runtime import StaleFrameError, UnverifiedSemanticsError

from ... import campaign
from ...wall.verify import legal, step
from . import candidate, paired, session


class OilTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixed = candidate.wrap(paired.base)

    def test_discount_on_same_roll_and_cap(self):
        for edition, expected_turn_cost in ((paired.base, 1), (self.fixed, 0)):
            with self.subTest(edition=edition.__name__):
                got = paired.scenario(True, edition)
                self.assertEqual(got['physical_hand'][2], ('Defend_G', 1, expected_turn_cost))
                self.assertEqual(got['original'][2], ('Defend_G', 1, 0))
                self.assertEqual(len(got['physical_hand']), 10)
                self.assertEqual(got['final_rng'][2], 15)
                self.assertEqual(len(got['changes']), expected_turn_cost)

    def test_held_drink_or_discard(self):
        drink = paired.scenario(False, self.fixed)
        self.assertEqual(drink['changes'], [])
        self.assertEqual(drink['queued'], [session.DRAW, session.COST])
        self.assertEqual([row[-1] for row in drink['original']], [-2, 2, 2, 3, 2, 3])
        self.assertEqual(drink['final_rng'][2], 5)
        self.assertTrue(paired.scenario(False, self.fixed, throw=True)['costs_unmodified'])

    def test_illegal_slot_stale_frames_and_reversed_effects(self):
        _, owner, before = paired.position(False, self.fixed)
        self.assertIn(70, legal(before))
        self.assertNotIn(71, legal(before))
        with self.assertRaises(UnverifiedSemanticsError):
            step(owner, before, 71)
        after = step(owner, before, 70)
        self.assertFalse(self.fixed.checks.audit_transition(before, 70, after))
        with self.assertRaises(StaleFrameError):
            step(owner, before, 70)
        values = list(after.state.vector)
        first = values.index(session.DRAW, session.START, session.START + 50)
        values[first:first + 2] = [session.COST, session.DRAW]
        swapped = replace(after, state=replace(after.state, vector=tuple(values)))
        self.assertIn('oil_cost_action_missing_after_draw', [r['kind'] for r in self.fixed.checks.audit_frame(swapped)])
        self.assertIn('oil_draw_and_cost_order', [r['kind'] for r in self.fixed.checks.audit_transition(before, 70, swapped)])

    def test_both_retail_event_files(self):
        for suffix in ('', '_ORDINARY'):
            record = campaign.read(session.HERE / ('ORIGINAL' + suffix + '.json'))
            raw = gzip.decompress((session.HERE / ('ORIGINAL_EVENTS' + suffix + '.jsonl.gz')).read_bytes())
            signed = campaign.read(session.HERE / 'MODULE.json')
            self.assertEqual(sha256(raw).hexdigest(), signed['retail_event_streams'][suffix or 'held'])
            self.assertEqual(sha256((session.HERE / 'OilObserver.java').read_bytes()).hexdigest(), record['observer'])
            events = list(map(json.loads, raw.splitlines()))
            self.assertEqual(record['seed'], 15)
            before, after = events[0], events[-1]
            self.assertEqual(after['pending'], [])
            if suffix:
                same_card = before['hand'][2]
                self.assertEqual(same_card[0], 'Defend_G')
                self.assertEqual(same_card, after['hand'][2])
                self.assertEqual((before['calls'], after['calls']), (6, 15))
            else:
                self.assertEqual(before['screen'], 'HAND_SELECT')
                queued = events[1]
                self.assertEqual(queued['pending'][-2:], ['DrawCardAction', 'RandomizeHandCostAction'])
                for field in ('hand', 'draw', 'discard', 'seed0', 'seed1', 'calls'):
                    self.assertEqual(before[field], queued[field])
                self.assertTrue(any('EmptyDeckShuffleAction' in e['pending'] for e in events))


if __name__ == '__main__':
    unittest.main()
