from unittest import TestCase
from . import edition,verify,session

class BottledPermanentRemoval(TestCase):
    def test_historical_fountain_keeps_the_original_card_and_reaches_next_smith(self):
        rows=verify.physical(edition)
        self.assertEqual(rows[0]['physical'][15],('Blade Dance',1,0,True))
        self.assertEqual(rows[1]['physical'][14],('Blade Dance',1,0,True))
        self.assertEqual(rows[1]['physical'][15][0],'Dagger Throw')
        self.assertFalse(rows[1]['physical'][15][3])
        self.assertEqual(rows[-1]['available'],list(range(110,124))+[173])

    def test_original_leave_skips_removal_and_all_other_resources(self):
        job,seq=verify.inputs();e,s,f=verify.source.replay(edition,job,seq[:89])
        deck=verify.smith.old.current_deck(e);v=f.state.vector
        after=verify.source.step(s,f,111)
        self.assertEqual(after.state.vector[:6],v[:6])
        self.assertEqual(session.observer().references(e._source._env),[-1,15,-1])
        self.assertEqual(verify.smith.old.current_deck(e),deck)

    def test_card_grid_source_has_positive_and_negative_controls(self):
        cases={row['case']:row for row in verify.grids()}
        self.assertTrue(cases['remove curse']['changed'])
        self.assertFalse(cases['remove noncurse after bottle']['changed'])
        self.assertTrue(cases['all three bottled and removing a noncurse']['changed'])
        self.assertEqual(cases['remove curse and a second selected card']['corrected'],[-1,13,-1])
