import unittest
from dataclasses import replace
from experiments.sa_calibration_round6.reference import read
from ... import timed_payment
from ...background_native.adjudicate import rows
from ...wall.verify import step
from . import adapter,verify


class OriginalPotionPair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = rows(verify.SOURCE/'recording/ACTIONS.jsonl')
        comparison = read(verify.SOURCE/'replays/timed-v60/COMPARISON.json')
        cls.row = raw[43]
        cls.engine = timed_payment.make_engine()
        session = timed_payment.make_session(cls.engine)
        frame = session.reset(comparison['seed'])
        for row in comparison['rows'][:43]:
            if row['status'] == 'executed':
                frame = step(session, frame, row['public_action'])
            for _, aid in row.get('incidental_actions', []):
                frame = step(session, frame, aid)
        cls.frame = frame

    def test_equal_prices_resolve_to_distinct_physical_bottles(self):
        bound = [adapter.bind(dict(self.row, aid=a), self.frame, self.engine) for a in (116,117)]
        self.assertEqual([a for a, _ in bound], [116,117])
        self.assertEqual([b['simulator_store_slot'] for _, b in bound], [10,11])
        self.assertEqual([b['price'] for _, b in bound], [55,55])

    def test_missing_model_button_is_still_bound_for_the_audit(self):
        # Independently derive the original entitlement so a missing model option is visible.
        allowed = list(self.frame.supported_actions)
        allowed[117] = False
        f = replace(self.frame, supported_actions=tuple(allowed))
        entry, evidence = adapter.bind(dict(self.row, aid=117), f, self.engine)
        self.assertEqual(entry, 117)
        self.assertFalse(f.supported_actions[entry])
        self.assertEqual(evidence['original_store_slot'], 1)

    def test_changed_public_price_cannot_match(self):
        v = list(self.frame.state.vector)
        v[322+(116-110)*6+3] += 1
        f = replace(self.frame, state=replace(self.frame.state, vector=tuple(v)))
        action, _ = adapter.bind(dict(self.row, aid=116), f, self.engine)
        self.assertIsNone(action)

if __name__=='__main__': unittest.main()
