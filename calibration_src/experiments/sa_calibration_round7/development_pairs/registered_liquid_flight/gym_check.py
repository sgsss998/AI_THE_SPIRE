"""Use the training API to distinguish direct, delayed and previously settled return choices."""
from pathlib import Path
from . import edition,gym_env
from ..registered_liquid_return_family import source
from ..registered_hand_bottle_rules.bark import souls

def run(pos,wait):
    job,old=source.original.registration(source.original.FOLDER/'1301.json.gz')
    gym=gym_env.SilentA20(process_master='registered native potion comparison')
    try:
        spec=job['process_rng'];v,info=gym.reset(seed=job['seed'],options=dict(process_words=spec['initial_words'],shop_pitch=spec['shop_pitch']))
        route=[*old['actions'][:-2],70]+([223] if wait else [])+[110+pos]
        for a in route:
            assert gym.action_masks()[a],(a,gym.frame.page)
            v,r,t,u,info=gym.step(a)
            assert not t and not u and tuple(v)==gym.frame.state.vector and tuple(gym.action_masks())==gym.frame.supported_actions
        ids=[i for i,b in enumerate(gym.action_masks()) if b]
        assert ids==([170] if pos==4 and not wait else [12,22,32,170])
        return dict(pos=pos,wait=wait,actions=len(route),final_menu=ids)
    finally:gym.close()
if __name__=='__main__':
    result=[run(4,False),run(4,True),run(3,False)]
    source.files.write(Path(__file__).with_name('GYM.json'),dict(signature=edition.interface_signature().state_sha256,cases=result));print(result)
