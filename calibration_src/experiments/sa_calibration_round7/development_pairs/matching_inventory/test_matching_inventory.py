import unittest
from collections import Counter
from itertools import permutations
from . import positions,session

files=positions.campaign
folder=positions.HERE
class MatchingInventory(unittest.TestCase):
    def test_each_real_retained_board_and_all_sequence_orders(self):
        report=files.read(folder/'PARITY.json');cases=files.read(folder/'POSITIONS.json')['indices']
        self.assertEqual(report['case_count'],38);self.assertEqual({r['index'] for r in report['rows']},set(cases))
        hits=upgrades=0
        for row in report['rows']:
            i=row['index'];case=files.read(folder/f'CASE_{i}.json')
            native=files.read(folder/f'RETAIL_{i}.json');sim=files.read(folder/f'BRANCHES_{i}.json')
            self.assertEqual(row['native_file_sha256'],files.sha(folder/f'RETAIL_{i}.json'))
            self.assertEqual(row['model_file_sha256'],files.sha(folder/f'BRANCHES_{i}.json'))
            self.assertEqual(case['layout'],native['comparison']['original_tiles'])
            self.assertEqual({(a,b) for a,b,got in sim['pairs']},set(permutations(range(12),2)))
            self.assertEqual({r['hit_last'] for r in sim['closings'] if r['returned_to_map']},{True,False})
            for a,b,got in sim['pairs']:
                want=case['layout'][b] if case['layout'][a][0]==case['layout'][b][0] else None
                self.assertEqual(got,want)
                hits+=got is not None;upgrades+=bool(got and got[1])
            self.assertEqual(sim['drops'],[105+j for j,p in enumerate(case['belt']) if p])
        self.assertEqual(report['ordered_pairs'],5016);self.assertEqual(upgrades,4);self.assertGreaterEqual(hits,456)

    def test_resource_and_relic_controls(self):
        for name,delta in [('unmatched',[0,0,0]),('frozen-power',[0,0,0]),('curse-resources',[6,6,9]),('curse-blocked',[0,0,0])]:
            control=files.read(folder/f'CONTROL_{name}.json')
            self.assertEqual(control['source'],session.rules['source']);self.assertEqual(control['stats_difference'],delta)
        self.assertEqual(files.read(folder/'CONTROL_frozen-power.json')['obtained'],[['Tools of the Trade',1]])
        blocked=files.read(folder/'CONTROL_curse-blocked.json')
        self.assertEqual(blocked['obtained'],[]);self.assertEqual(blocked['counters_before'][-1][1]-blocked['counters_after'][-1][1],1)
        self.assertEqual(len(files.read(folder/'NEGATIVE.json')['rejected']),10)

    def test_actual_policies_run_past_the_event(self):
        terminal=files.read(folder/'NATURAL.json')
        rows=[files.read(folder/f'NATURAL_{i}.json') for i in terminal['cases']]
        self.assertEqual(len(rows),38);self.assertEqual(terminal['outcomes'],dict(Counter(r['reason'] for r in rows)))
        for r in rows:self.assertTrue(r['repeat']['matched'] and r['actions']>r['prefix_verified'])
if __name__=='__main__':unittest.main()
