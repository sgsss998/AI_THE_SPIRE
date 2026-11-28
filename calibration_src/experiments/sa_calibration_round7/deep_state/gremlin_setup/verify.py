from pathlib import Path
from tempfile import TemporaryDirectory
from . import candidate
from ..gremlin_leader.verify import at,step
from ...hand_edges.verify import build,probe
from ..natural.run import follow,read,write,replay
from experiments.policy_setup_confirmation.verify import native_points,native_modal_ids
from experiments.ordinary_reward_hooks193.audit import dump
from silent_env.runtime import StaleFrameError
HERE=Path(__file__).resolve().parent

def verify():
    openings=read(HERE/'OPENINGS.json');results=[]
    rows=native_points();screens=[sorted(native_modal_ids(p.payload)) for p in rows if p.payload['screen']=='HAND_SELECT']
    assert len(screens)==7
    rule='\n'.join(dump(('actions.unique.SetupAction',))['actions.unique.SetupAction']['update()V'])
    assert 'HandCardSelectScreen.open' in rule and rule.count('CardGroup.moveToDeck')==2 and rule.count('AbstractCard.freeToPlayOnce')==2
    with TemporaryDirectory() as tmp:
        observer=probe(str(build(Path(tmp))))
        for name,r in openings.items():
            e,s,f=at(candidate,r['seed'],r['actions']);e0,s0,old=at(candidate.base,r['seed'],r['actions'])
            assert not any(old.supported_actions) and f.page==old.page=='SETUP_HAND'
            hand,draw=observer.cards(e._source._env,f.engine_steps);order=list(range(len(hand)));initial=[i for i,b in enumerate(f.supported_actions) if b]
            assert initial==[110+i for i in order]
            for slot in range(len(hand)):
                f=step(s,f,110+order.index(slot));order.remove(slot)
                assert f.state.vector[2684+slot]==-1 and f.supported_actions[179] and not f.action_gaps
                assert observer.cards(e._source._env,f.engine_steps)==(hand,draw)
                f=step(s,f,179);order.append(slot)
            first=order[0];chosen=next((i for i in reversed(order[1:]) if hand[i][3]>0),order[-1])
            v=f;f=step(s,f,110+order.index(first));order.remove(first)
            try:step(s,v,110)
            except StaleFrameError:pass
            else:raise AssertionError('stale selection was accepted')
            f=step(s,f,110+order.index(chosen));order.remove(chosen);order.append(first)
            assert f.state.vector[2684+chosen]==-1
            f=step(s,f,172);now,stack=observer.cards(e._source._env,f.engine_steps);top=list(hand[chosen])
            top[5]=int(bool(top[5] or top[3]>0));assert now==[hand[i] for i in order] and stack==draw+[top] and any(f.supported_actions)
            result=follow(r['seed'],-62,0,cap=1600,flavor=34,edition=candidate,explicit_actions=r['actions'])
            result['independent_replay']=replay(result);write(HERE/(name+'.json'),result)
            results.append(dict(route=name,steps=len(r['actions']),initial=initial,hand_size=len(hand),committed_source_slot=chosen,
                     uid=top[1],free=bool(top[5]),new_page=f.page,new_inputs=len(result['actions']),reason=result['reason'],
                     peak=result['peak'],end=result['end'],replay=result['independent_replay']))
            print(results[-1],flush=True)
    write(HERE/'RESULT.json',dict(retail_select_screens=screens,rule='SetupAction.update',routes=results))
if __name__=='__main__':verify()
