from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json
from ..gremlin_leader.verify import at,step
from ..natural.run import read,write
from ...hand_edges.verify import build,probe
from ...regression import replay
from . import candidate
from silent_env.runtime import StaleFrameError
from experiments.ordinary_reward_hooks193.audit import dump
from experiments.policy_setup_confirmation.verify import native_points,native_modal_ids
HERE=Path(__file__).resolve().parent
R7=HERE.parents[1]
def run():
    filepath=R7/'regression/5482541358c26a068ff5fee3bdea234316d701a609dbe8ce39a9a283e55221f5/games.jsonl.gz'
    with gzip.open(filepath,'rt') as file:old=next(x for line in file if (x:=json.loads(line))['seed']==3000044)
    seed=old['seed'];line=old['actions'];out=[]
    record=replay((candidate.__name__,3152,old));write(HERE/'FIXED.json',record)
    print('fixed',record['reason'],record['page'],record['engine_floor'],len(record['actions']),record.get('cause'),flush=True)
    with TemporaryDirectory() as tmp:
        o=probe(str(build(Path(tmp))))
        for ix in (0,1):
            e,s,f=at(candidate,seed,line);h,d=o.cards(e._source._env,f.engine_steps)
            assert len(h)==2 and h[0][0]==h[1][0] and h[0][1]!=h[1][1]
            assert [i for i,b in enumerate(f.supported_actions) if b]==[110,111]
            before=f;f=step(s,f,110+ix);assert o.cards(e._source._env,f.engine_steps)==(h,d)
            assert f.supported_actions[179] and f.supported_actions[172];f=step(s,f,179)
            try:step(s,before,110)
            except StaleFrameError:pass
            else:raise AssertionError('stale Setup frame')
            # Removing from the selected area returns that card at the right of the hand.
            f=step(s,f,111);f=step(s,f,172);hand,stack=o.cards(e._source._env,f.engine_steps)
            top=list(h[ix]);top[5]=int(bool(top[5] or top[3]>0))
            assert hand==[h[1-ix]] and stack==d+[top] and any(f.supported_actions)
            out.append(dict(slot=ix,name=e._source._backend.CARD_IDS[top[0]-1],uid=top[1],new_top=stack[-1],other=hand[0],remaining_actions=sum(f.supported_actions)))
    tracked=[sorted(native_modal_ids(p.payload)) for p in native_points() if p.payload['screen']=='HAND_SELECT'];assert len(tracked)==7
    rt=dump(('actions.unique.SetupAction','powers.CurlUpPower'));setup=rt['actions.unique.SetupAction']['update()V']
    assert 'CardGroup.moveToDeck' in ''.join(setup) and 'AbstractCard.freeToPlayOnce' in ''.join(setup)
    again=replay((candidate.__name__,3152,old))
    assert again['reason']==record['reason'] and again['actions']==record['actions'] and again['engine_floor']==record['engine_floor']
    continued=replay((candidate.__name__,3152,dict(record,cap=2000)))
    assert continued['reason']=='loss' and continued['actions'][:len(record['actions'])]==record['actions']
    write(HERE/'CONTINUED.json',continued)
    write(HERE/'RESULT.json',dict(extended_reason=continued['reason'],extended_floor=continued['engine_floor'],
          extended_inputs=len(continued['actions']),seed=seed,old_prefix=len(line),old_page=old['page'],branches=out,original_choice_screens=tracked,
          new_reason=record['reason'],new_page=record['page'],floor=record['engine_floor'],inputs=len(record['actions']),
          historical_policy_repeated=True,prior_actions_unchanged=record['actions'][:len(line)]==line))
if __name__=='__main__':run()
