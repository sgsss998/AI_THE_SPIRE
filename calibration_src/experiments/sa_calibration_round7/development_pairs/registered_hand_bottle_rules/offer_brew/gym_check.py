"""Use the trainer's normal reset, menu and step API on every original brew/reward branch."""
from . import edition
from .gym_env import SilentA20
from .. import source
from ...elite_modifiers.paired_orders import POTIONS

def run():
    case=source.campaign.read(source.HERE/'LATER_9005.json');job=case['job'];rng=job['process_rng']
    results=[]
    for k in range(3):
        for mode in ('retain','use','discard'):
            g=SilentA20(process_master='registered-colorless-brew')
            g.reset(seed=job['seed'],options=dict(process_words=rng['initial_words'],shop_pitch=rng['shop_pitch']))
            def advance(a):
                assert g.action_masks()[a]
                x,r,t,tr,i=g.step(a)
                assert not t and not tr and tuple(x)==g.frame.state.vector
            for a in case['prefix']:advance(a)
            before=tuple(g.frame.state.vector[322:346])
            assert list(g.action_masks().nonzero()[0])==[70,105,110,111,112]
            if mode!='retain':
                advance(70 if mode=='use' else 105)
                assert list(g.action_masks().nonzero()[0])==[110,111,112] and before==tuple(g.frame.state.vector[322:346])
                assert list(g.frame.state.vector[17:19])==[0,0]
                try:g.step(70)
                except ValueError:pass
                else:raise AssertionError('Reused the consumed bottle')
            advance(110+k)
            belt=[POTIONS.get(v,'Potion Slot') for v in g.frame.state.vector[17:19]]
            expected=source.campaign.read(edition.HERE/f'RETAIL_{mode}_{k}.json')['rows'][-1]['witness']['belt']
            assert belt==expected
            results.append(dict(choice=k,mode=mode,final_belt=belt))
            g.close()
    source.campaign.write(edition.HERE/'GYM.json',dict(signature=edition.interface_signature().state_sha256,paths=results))
if __name__=='__main__':run()
