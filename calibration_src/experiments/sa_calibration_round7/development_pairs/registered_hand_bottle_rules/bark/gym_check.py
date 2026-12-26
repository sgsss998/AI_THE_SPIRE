"""Replay actual #524 input through Gymnasium, including toggles, wait masks and native energy payment."""
from .gym_env import SilentA20
from . import edition, souls
from .. import source


def run():
    case=source.campaign.read(source.HERE/'CASE_524.json');job=case['job'];rng=job['process_rng']
    results=[]
    for waits,expected in [(0,1),(1,0),(2,0)]:
        env=SilentA20(process_master='registered-original-grid')
        obs,info=env.reset(seed=job['seed'],options=dict(process_words=rng['initial_words'],shop_pitch=rng['shop_pitch']))
        def go(a):
            assert env.action_masks()[a]
            obs,reward,term,trunc,info=env.step(a)
            assert not term and not trunc and tuple(obs)==env.frame.state.vector
            return info
        for a in [*case['prefix'],110,70,172]:go(a)
        assert list(env.action_masks().nonzero()[0])==[*range(110,117),223]
        for a in [110,110,115]:go(a)
        assert souls.decode(env.frame.state.vector)[1]==5
        for _ in range(waits):go(223)
        assert bool(env.action_masks()[223])==(waits<2)
        go(112)
        hand,_=edition.physical.single.objects(env.engine._source._env)
        assert hand[3][4]==expected
        before=env.frame.state.vector
        go(13)
        after=env.frame.state.vector
        assert before[901]-after[901]==expected and before[994]-after[994]==6
        results.append(dict(waits=waits,cost=expected,before_energy=before[901],after_energy=after[901],damage=6))
        env.close()
    source.campaign.write(edition.HERE/'GYM.json', dict(signature=edition.interface_signature().state_sha256,
        seed=job['seed'],process=rng,geometry=[3657,224],outcomes=results))

if __name__=='__main__':run()
