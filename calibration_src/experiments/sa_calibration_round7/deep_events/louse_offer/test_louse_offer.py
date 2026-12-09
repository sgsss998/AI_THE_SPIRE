from unittest import TestCase
from . import candidate,verify
from ..distilled import sample
class QueuedPower(TestCase):
    def test_seeded_confirm_reveals_three_cards_and_actual_skip(self):
        sealed=sample.read(verify.HERE/'RESULT.json');native=sample.read(sample.HERE/'NATIVE_louse0.json')
        self.assertEqual([x[0] for x in native['rows'][-2]['before']['offers']],sealed['branches'][0]['faces'])
        self.assertIn('skip',native['rows'][-2]['before']['cmds'])
        source,e,s,f,_=verify.prepare();self.assertEqual(sample.keys(f),[110,111,112,177])
        f=sample.step(s,f,177);self.assertEqual(sample.compact(e,f)['hand'],['Defend_G'])
        self.assertEqual(f.action_gaps,())
    def test_throwing_the_potion_away_never_creates_queued_choices(self):
        r=sample.read(verify.INPUT);e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(r['seed'])
        for index,a in enumerate(r['actions']):
            f=sample.step(s,f,105 if index==167 else a)
        self.assertEqual(sample.compact(e,f)['hand'],['Defend_G'])
        self.assertIn(170,sample.keys(f));self.assertFalse(any(f.supported_actions[110:113]))
