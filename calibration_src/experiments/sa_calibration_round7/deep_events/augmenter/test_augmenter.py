import unittest
from . import candidate,sample,session

class Augmenter(unittest.TestCase):
    def test_ordered_original_outputs_and_seed_state(self):
        seeds={r['seed']:r for r in sample.read(sample.HERE/'INPUTS.json')}
        original=sample.read(sample.HERE/'ORIGINAL.json')['results']
        self.assertEqual(original['control']['positions'],[3,4,5,6])
        for seed,r in seeds.items():
            retained=original[str(seed)];positions=retained['positions']
            self.assertEqual(positions,[i for i,c in enumerate(r['deck']) if c[0] not in session.NEVER_REMOVE])
            self.assertEqual({tuple(p[:2]) for p in retained['pairs']},{(i,j) for i in positions for j in positions if i!=j})
            for i,j,a,r1,b,r2 in retained['pairs']:
                names=[r['deck'][k][0] for k in (i,j)]
                self.assertEqual(session.expected(names[:1],r['rng']),((a,),tuple(r1)))
                self.assertEqual(session.expected(names,r['rng']),((a,b),tuple(r2)))
    def test_physical_orders_match_the_public_session(self):
        original=sample.read(sample.HERE/'ORIGINAL.json');dig=sample.sha(sample.HERE/'ORIGINAL.json')
        for seed in sample.SEEDS:
            public=sample.read(sample.HERE/f'PUBLIC_{seed}.json')
            self.assertEqual(public['source'],dig)
            pairs=original['results'][str(seed)]['pairs']
            self.assertEqual(public['pairs'],[dict(i=i,j=j,first=a,second=b) for i,j,a,r1,b,r2 in pairs])

    def test_physical_selection_and_full_narrow_f20(self):
        r=next(s for s in sample.read(sample.HERE/'INPUTS.json') if s['module']=='narrow')
        e,s,_,f=sample.at(r,candidate)
        self.assertEqual(f.page,session.PAGE)
        self.assertEqual([i for i,on in enumerate(f.supported_actions) if on],list(range(110,131)))
        old=session.current_deck(e)
        # Same face, different permanent objects, including undo.
        for a in (111,111,111,110):f=sample.step(s,f,a)
        self.assertEqual(f.page,'PERMANENT_CARD_LEAVE')
        new=session.current_deck(e);self.assertEqual(new[:-2],tuple(c for i,c in enumerate(old) if i not in (1,2)))
        self.assertEqual([e._source._backend.CARD_IDS[c[0]-1] for c in new[-2:]],['Bullet Time','Backstab'])
        self.assertEqual(sample.step(s,f,110).state.vector[6],5)

if __name__=='__main__':unittest.main()
