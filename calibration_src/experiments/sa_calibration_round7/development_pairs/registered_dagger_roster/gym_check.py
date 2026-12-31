"""Use the standard Gym API for every position and compare all pre-overflow menus to the old edition."""
from hashlib import sha256
from struct import pack
import gzip,json
import numpy as np
from ..registered_unified_candidate import edition as old
from ..following_combat.capture import replay,step
from ..registered_dagger_boundary import source
from . import edition,gym_env
from ... import campaign

def main():
    record=campaign.read(edition.HERE/'NATURAL_2069.json')
    route=edition.HERE/'ROUTE_2069.json.gz'; assert campaign.sha(route)==record['source']
    row=json.loads(gzip.decompress(route.read_bytes()));job=campaign.read(source.HERE/'CASE_2069.json')['job']
    e,s,f=replay(edition,job,[]);eo,prior,baseline=replay(old,job,[])
    g=gym_env.SilentA20(process_master='registered-snake-gym-compatibility')
    rng=job['process_rng']
    obs,_=g.reset(seed=job['seed'],options=dict(process_words=rng['initial_words'],shop_pitch=rng['shop_pitch']))
    checked=old_checked=seven=0; h=sha256();end=None
    try:
        for i,a in enumerate([*row['actions'],None]):
            assert np.array_equal(np.asarray(f.state.vector),obs)
            assert tuple(g.action_masks())==f.supported_actions
            assert g.frame.action_version==edition.interface_signature().action_version
            if i<627:
                assert (baseline.state.vector,baseline.supported_actions,baseline.policy_mask)==(f.state.vector,f.supported_actions,f.policy_mask)
                old_checked+=1
                if f.snake_roster is not None and len(f.snake_roster.bodies)==7:seven+=1
            h.update(pack('<3657f',*obs));h.update(bytes(f.supported_actions))
            checked+=1
            if a is None:break
            if i<626:baseline=step(prior,baseline,a)
            f=step(s,f,a);obs,reward,term,trunc,info=g.step(a)
            assert not trunc and term==f.done
            if term:end=info['ending']
        assert end=='loss' and f.done and seven>0
    finally:g.close()
    result=dict(signature=edition.interface_signature().state_sha256,index=2069,seed=job['seed'],public_positions=checked,
                decisions=len(row['actions']),old_prefix_positions_matched=old_checked,old_seven_body_positions_matched=seven,
                observation_and_menu_sha256=h.hexdigest(),ending=end)
    campaign.write(edition.HERE/'GYM_2069.json',result);print(result)
if __name__=='__main__':main()
