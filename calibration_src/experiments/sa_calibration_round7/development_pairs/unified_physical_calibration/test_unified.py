"""Read the saved proofs. The source replay for each proof is counterexamples.py."""
import json
import unittest
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent
def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())

class RegisteredPhysics(unittest.TestCase):
    def test_registration_and_incompatible_versions(self):
        gate=read('INTERFACE')
        self.assertEqual(len(gate['rejected']),7)
        self.assertEqual(gate['geometry']['observation_dimension'],3652)
        self.assertEqual(gate['geometry']['actions'],224)
        entries=read('REGISTRATION')
        self.assertEqual(entries['signature'],gate['signature'])
        self.assertEqual([r['count'] for r in entries['sources']],[200,10000])
        self.assertEqual(entries['dispatched_by_this_test'],0)
        for row in entries['sources']:
            self.assertCountEqual(row['rejected'],('strategy','seed','rng','pitch'))
        batches=read('STARTED')
        for key in ('development','fixed'):
            self.assertTrue(batches[key]['repeat']['matched'])
        self.assertEqual(batches['signature']['state_sha256'],gate['signature'])
    def test_fourth_act_and_natural_routes(self):
        read_result=lambda n:read('PROOF_'+n)['results']
        late=read_result('fourth')
        self.assertEqual((len(late['scenarios']),late['states']),(12,100))
        self.assertEqual(late['victory']['final_player_hp'],1)
        self.assertEqual(late['victory']['physical_actions'],13)
        self.assertEqual((late['victory']['original_acknowledgements'],late['victory']['model_acknowledgements']),(1,0))
        twins=read_result('second_boss')
        self.assertEqual((twins['states'],twins['actions'],twins['terminal_panache'],twins['issues']),(21,20,5,[]))
        rebirth=read_result('rebirth')
        self.assertEqual(rebirth['input_steps'],1278)
        self.assertEqual(rebirth['root']['mask'],[105,110,111,112,113,114,172])
        for branch in rebirth['branches']:
            self.assertEqual(branch['after']['monsters'][-1][1],320)
        same=read_result('compatibility')
        self.assertEqual((same['ordinary_decisions'],same['clone_actions']),(40,11))
    def test_manifest_has_exact_sources(self):
        lock=read('PUBLISH_RUNTIME')
        self.assertEqual(lock['signature'],read('INTERFACE')['signature'])
        for name,digest in lock['files'].items():
            self.assertEqual(sha256((HERE/name).read_bytes()).hexdigest(),digest,name)

if __name__=='__main__':unittest.main()
