import json,unittest
from . import build,audit
from .. import paired
def load(name):return json.loads((audit.HERE/(name+'.json')).read_bytes())
class NativeFourth(unittest.TestCase):
    def test_all_moves_and_public_projection(self):
        after,before,linked=load('RESULTS'),load('BEFORE_SEARCH_MENU'),load('LINKED')
        self.assertEqual(after['signature'],build.signature(True))
        self.assertEqual(linked['native_signature'],after['signature'])
        self.assertEqual(sum(x['counterfactual_vec_actions'] for x in after['cases']),261)
        self.assertEqual(sum(x['static_edges'] for x in after['cases']),241)
        self.assertEqual(sum(len(x['pruned_static_actions']) for x in before['cases']),4)
        self.assertTrue(all(not x['pruned_static_actions'] and not x['unresolved'] for x in after['cases']))
        self.assertEqual(sum(x['states'] for x in linked['samples']),61)
        self.assertTrue(all(x['widths']==[[3652,224]] for x in linked['samples']))
        earlier=load('HISTORICAL_MENU')['issues']
        self.assertEqual(len(earlier),6);self.assertEqual(sum(len(x['missing']) for x in earlier),18)
        self.assertFalse(any(x['extra'] for x in earlier))
    def test_real_terminal_and_vector_rollover(self):
        for name,parallel,workers in [('SERIAL',False,{1}),('OPENMP',True,{1,2})]:
            r=load(name);self.assertEqual(r['openmp'],parallel);self.assertEqual({x['threads'] for x in r['runs']},workers)
            for trial in r['runs']:
                rows=trial['lanes'];self.assertEqual(len(rows),7)
                self.assertEqual({x['case'] for x in rows if x['terminal']},{'shield-pass','heart-fragile','victory-35'})
                self.assertEqual({x['case'] for x in rows if x['win']},{'victory-35'})
        self.assertTrue(load('ORDINARY')['identical'])
    def test_current_archive_runs_one_physical_transition(self):
        mod=build.load(True);e,s,f,receipt=audit.baseline('shield-left')
        command=receipt['rows'][0]['command']
        raw=audit.physical(e,f)[paired.action(command)][0]
        before=e._source._env;native=audit.make_batch(mod,[before],35)
        import numpy as np
        self.assertFalse(native.step(np.array([raw],dtype=np.int32)))
        state=native._state(0,False);physical=mod.battle(state)
        self.assertEqual(physical['actors'][0][1],0);self.assertEqual(physical['actors'][1][1],180)
        self.assertFalse(physical['surrounded']);self.assertEqual(physical['facing'],1)
        child=mod.branch(before,raw);self.assertTrue(child.pop('enumerated'));self.assertEqual(child,physical)
        self.assertTrue(mod.battle(before)['surrounded'])
if __name__=='__main__':unittest.main()
