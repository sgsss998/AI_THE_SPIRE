import unittest
from .value_verify import specs,run,SEEDS
class ValueRules(unittest.TestCase):
    def test_each_new_family_at_its_original_stop(self):
        gold=[task for task in specs() if task[1]==['gold','show0','card0']]
        self.assertEqual(set(SEEDS),{t[0]['seed'] for t in gold})
        for task in gold:run(task)
    def test_thief_steals_on_final_tick(self):
        task=next(t for t in specs() if t[1]==['returned','gold'])
        delta=[r['delta'] for r in run(task)['steps']]
        self.assertEqual(delta,[20,12,0])
