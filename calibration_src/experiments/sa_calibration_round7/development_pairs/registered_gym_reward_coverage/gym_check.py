"""Check the training API on all original inputs and disclose every change from the earlier matched run."""
from hashlib import sha256
from struct import Struct
import math
from ..registered_discovery_repairs import edition as earlier
from ..registered_retail_convergence import heart
from ..following_combat.capture import step,legal
from . import edition,gym_env,survey

def check(module,adapter,directory):
    plan=survey.campaign.files.read(survey.arena.HERE/'ACT4_FURTHEST.json');seed=plan['seed'];acts=plan['actions']
    old=earlier.make_session();base=old.reset(seed,ascension=20,final_act=True)
    physical=module.make_engine();session=module.make_session(physical);f=session.reset(seed,ascension=20,final_act=True)
    rng=physical._courier_reward_process.record
    wrapped=adapter.SilentA20(process_master='retail-heart-gym-compatibility')
    previous=sha256();current=sha256();packer=Struct('<3657f');updates=[];deltas=[];milestones=[];paid=0.;ending=None;reached=0;first=None
    try:
        obs,_=wrapped.reset(seed=seed,options=dict(process_words=rng['process_initial_words'],shop_pitch=rng['audible_purchase']))
        for n,a in enumerate([*acts,None]):
            assert tuple(obs)==f.state.vector and tuple(wrapped.action_masks())==f.supported_actions,('Gym S/A',n)
            assert f.state.vector==base.state.vector,('state',n)
            previous.update(packer.pack(*base.state.vector));previous.update(bytes(base.supported_actions))
            current.update(packer.pack(*f.state.vector));current.update(bytes(f.supported_actions))
            if f.supported_actions!=base.supported_actions:
                cause=dict(boundary=n,added=sorted(set(legal(f))-set(legal(base))),removed=sorted(set(legal(base))-set(legal(f))))
                deltas.append(cause)
                assert n in (266,267,268,329) and not cause['removed']
            if f.action_gaps!=base.action_gaps:updates.append(dict(boundary=n,was=list(base.action_gaps),now=list(f.action_gaps)))
            if a is None:
                assert f.done and base.done and f.state.vector[:5]==(31,66,74,56,4)
                break
            if int(f.state.vector[3]) in (50,51,52,55,56) and (not milestones or milestones[-1]['floor']!=f.state.vector[3]):
                milestones.append(dict(floor=int(f.state.vector[3]),step=n))
            assert wrapped.action_masks()[a]
            f=step(session,f,a);base=step(old,base,a)
            obs,reward,term,trunc,info=wrapped.step(a)
            assert not trunc and term==f.done and math.isfinite(reward)
            reached=n+1;paid+=reward
            if term:ending=dict(ending=info.get('ending'),reward=reward,hp=int(obs[0]),max_hp=int(obs[1]),gold=int(obs[2]))
        expected=survey.campaign.files.read(heart.HERE/'HEART.json')['full_state_and_action_stream']
        assert previous.hexdigest()==expected and ending and ending['ending']=='heart_win' and reached==837
    except (ValueError,RuntimeError,AssertionError) as err:
        first=dict(completed=reached,next_action=acts[reached] if reached<len(acts) else None,
                   resulting_floor=int(f.state.vector[3]),resulting_screen=f.page,resulting_gaps=list(f.action_gaps),error=str(err))
    finally:wrapped.close()
    result=dict(edition=module.interface_signature().state_sha256,seed=seed,completed=reached,planned=len(acts),first_difference=first,
                legacy_stream=previous.hexdigest(),current_stream=current.hexdigest(),menu_changes=deltas,verified_menus=updates,late_floors=milestones,
                terminal=ending,total_reward=paid)
    survey.campaign.files.write(directory/'GYM_REPLAY.json',result);print(result,flush=True)
    if first:raise AssertionError(first)
if __name__=='__main__':check(edition,gym_env,survey.HERE)
