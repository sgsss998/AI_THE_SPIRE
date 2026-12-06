from dataclasses import replace
from types import SimpleNamespace
from unittest import TestCase
from ..... import process_room_decisions as other
from . import compose,geometry,edition,runner,batch,verify

class ReversibleMapIntegration(TestCase):
    def test_two_real_parent_signatures_can_be_used_side_by_side(self):
        expected=edition.parent.interface_signature()
        signed=other.interface_signature()
        self.assertNotEqual(expected.state_sha256,signed.state_sha256)
        with self.assertRaisesRegex(ValueError,'declared parent'):compose.wrap(other,expected)
        second=compose.wrap(other,signed)
        with geometry.for_runtime(edition):
            first=geometry.describe(edition.interface_signature())
            with geometry.for_runtime(second):
                two=geometry.describe(second.interface_signature())
                self.assertEqual((first.width,first.actions,first.extra_at),(two.width,two.actions,two.extra_at))
                with self.assertRaises(ValueError):geometry.describe(edition.interface_signature())
                self.assertEqual(geometry.smoke_offset(two),3429)
            self.assertEqual(geometry.describe(edition.interface_signature()),first)
        with self.assertRaisesRegex(ValueError,'does not match'):
            bogus=SimpleNamespace(map_return_parent=other,interface_signature=edition.interface_signature)
            with geometry.for_runtime(bogus):pass
        anchor=verify.read(verify.context.campaign.RUNS/batch.SOURCE/'manifest.json')['jobs'][0]
        process=anchor['process_rng']
        row=runner.trial(anchor['seed'],anchor['strategy'],4,runtime=second,verify_repeat=True,
                         engine_config=dict(process_words=process['initial_words'],purchase_sound=process['shop_pitch']))
        self.assertTrue(row['determinism']['matched'])
        self.assertEqual(row['model_interface']['observation'],3445)
        self.assertEqual(row['process_rng']['process_initial_words'],process['initial_words'])

    def test_absent_or_wrong_width_evidence_is_rejected(self):
        with self.assertRaises(ValueError):geometry.describe(replace(edition.interface_signature(),observation_dimension=3439))
        orphan=SimpleNamespace(interface_signature=other.interface_signature)
        with self.assertRaisesRegex(ValueError,'Declare map_return_parent'):
            with geometry.for_runtime(orphan):pass
