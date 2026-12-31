"""Exercise all 837 ordinary actions through the actual masked Gym entry and inspect the terminal reward."""
from hashlib import sha256
from struct import Struct
import json,math
from . import campaign,edition,gym_env
from ..natural_act_four import arena
from ..registered_retail_convergence import heart
from ...late_shops.courier.training import process

def run():
    plan=campaign.files.read(arena.HERE/'ACT4_FURTHEST.json')
    seed=plan['seed'];probe=edition.make_engine();session=edition.make_session(probe)
    ref=session.reset(seed,ascension=20,final_act=True)
    native=probe._courier_reward_process.record
    options=dict(process_words=native['process_initial_words'],shop_pitch=native['audible_purchase'])
    env=gym_env.SilentA20(process_master='retail-heart-gym-compatibility')
    nums=Struct('<3657f');h=sha256();total=0.0;milestones=[];at=0;first=None;ending=None
    try:
        obs,info=env.reset(seed=seed,options=options)
        for at,action in enumerate([*plan['actions'],None]):
            expected=ref.state.vector
            if tuple(obs)!=expected or tuple(map(bool,env.action_masks()))!=ref.supported_actions:
                raise ValueError('Model and Gym current state or legal objects differ')
            h.update(nums.pack(*expected));h.update(bytes(ref.supported_actions))
            if action is None:
                assert ref.done and ref.state.vector[:5]==(31,66,74,56,4)
                break
            if int(ref.state.vector[3]) in (50,51,52,55,56) and (not milestones or milestones[-1]['floor']!=int(ref.state.vector[3])):
                milestones.append(dict(step=at,floor=int(ref.state.vector[3]),hp=int(ref.state.vector[0])))
            assert env.action_masks()[action]
            last=ref;ref=session.step(action,frame_id=last.frame_id,action_version=last.action_version)
            obs,reward,terminal,truncated,info=env.step(action)
            assert math.isfinite(reward) and not truncated and terminal==ref.done
            if terminal:ending=dict(reward=reward,info={k:v for k,v in info.items() if k in ('outcome','terminal_stage','stage')},hp=int(obs[0]),max_hp=int(obs[1]),gold=int(obs[2]))
            total+=reward
    except (AssertionError,ValueError,RuntimeError) as ex:
        first=dict(before_action=at+1,action=plan['actions'][at] if at<len(plan['actions']) else None,
            error=type(ex).__name__,message=str(ex),game_floor=int(ref.state.vector[3]),screen=ref.page,gaps=ref.action_gaps)
    finally:env.close()
    out=dict(signature=edition.interface_signature().state_sha256,seed=seed,expected_decisions=len(plan['actions']),fully_exercised=first is None,
        inputs_completed=at if first else len(plan['actions']),first_difference=first,late_stages=milestones,terminal=ending,
        state_and_menu_sha256=h.hexdigest(),reference_sha256=campaign.files.read(heart.HERE/'HEART.json')['full_state_and_action_stream'],
        summed_training_reward=total)
    campaign.files.write(campaign.HERE/'GYM_HEART.json',out)
    print(out,flush=True)
    if first:raise AssertionError(first)
    assert ending and out['state_and_menu_sha256']==out['reference_sha256']
if __name__=='__main__':run()
