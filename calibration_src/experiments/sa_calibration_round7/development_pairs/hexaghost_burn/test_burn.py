from copy import deepcopy
import unittest
from . import probe
from .receipts import receipt
from ..card_instances_fresh.prefix import journal
from ... import campaign

class OriginalBurnReceipts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row=journal(probe.SOURCE/'ACTIONS.jsonl')[177]
        lo,hi=[cls.row[k]['raw']['capture_alignment']['native_record_sequence'] for k in ('before','after')]
        original=next((probe.SOURCE/'native_oracle').rglob('native_oracle.jsonl'))
        cls.calls=[r for r in journal(original) if r['kind']=='native_card_invoked' and lo<r['seq']<=hi]
        cls.model=campaign.read(probe.HERE/'PHYSICAL.json')['by_action']['178']

    def test_observed_original(self):
        r=receipt(self.row,self.calls,self.model)
        self.assertEqual((r['burn_damage'],r['enemy_damage'],r['block'],r['model_hp']),(4,12,10,60))

    def test_unrelated_or_incomplete_calls(self):
        for altered in (self.calls[::-1],self.calls[:1],self.calls*2):
            self.assertIsNone(receipt(self.row,altered,self.model))
        for keys,value in [(('card','uuid'),'unrelated'),(('card','upgrades'),1),(('target','status'),'matched_by_object_identity'),
                           (('card','id'),'Doubt'),(('hand_position','index'),1),(('card','dont_trigger_on_use'),False)]:
            altered=deepcopy(self.calls);altered[0]['data'][keys[0]][keys[1]]=value
            self.assertIsNone(receipt(self.row,altered,self.model))

    def test_real_and_model_outcome_required(self):
        for phase,name in [('after','hp'),('before','turn'),('before','block'),('before','hp')]:
            changed=deepcopy(self.model);changed[phase][name]+=1
            self.assertIsNone(receipt(self.row,self.calls,changed))
        changed=deepcopy(self.model);changed['before']['model_hand'][0][1]=1
        self.assertIsNone(receipt(self.row,self.calls,changed))
        changed=deepcopy(self.row);changed['after']['raw']['game_state']['current_hp']-=1
        self.assertIsNone(receipt(changed,self.calls,self.model))

if __name__=='__main__':unittest.main()
