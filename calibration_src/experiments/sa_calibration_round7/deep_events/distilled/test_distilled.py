from unittest import TestCase
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from . import candidate,sample,verify

class DistilledChaos(TestCase):
    def test_all_original_physical_outcomes(self):
        for i in range(3):
            with self.subTest(branch=i):self.assertEqual(verify.verify(i)['physical_target'],1)

    def test_no_skip_or_expired_menu(self):
        e,s,f,_=sample.at(candidate)
        with self.assertRaises((UnverifiedSemanticsError,ValueError)):sample.step(s,f,177)
        after=sample.step(s,f,110)
        with self.assertRaises(StaleFrameError):sample.step(s,f,111)
        self.assertEqual(sample.compact(e,after)['hand'],['Crippling Poison'])

    def test_discarding_the_potion_opens_no_offer(self):
        e,s,f,_=sample.at(candidate,38)
        self.assertIn(105,sample.keys(f));f=sample.step(s,f,105)
        self.assertEqual(sample.keys(f),[170]);self.assertFalse(e._raw.choice_metadata['selection']['combat_select_active'])
