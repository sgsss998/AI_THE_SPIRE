"""Replay every v34 gap and exercise counterfactual physical selections against independent rules."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json,subprocess
from experiments.neow_transform_two193.random_audit import java_rng,load_pools
from experiments.sa_calibration_round7.match_board.observation import faces
from . import candidate,survey
from .session import board
step=survey.step
HERE=survey.HERE


def replay(seed,actions):
    engine=candidate.make_engine();session=candidate.make_session(engine);frame=session.reset(seed)
    for action in actions:frame=step(session,frame,action)
    return engine,session,frame


def available(frame):
    assert frame.policy_mask is not None and frame.policy_mask==frame.supported_actions and not frame.action_gaps,frame.page
    return [i for i,on in enumerate(frame.supported_actions) if on]


@lru_cache(maxsize=64)
def original_card(seed):
    pools,cards=load_pools();signed=(seed+(1<<63))%(1<<64)-(1<<63)
    out=subprocess.check_output([*java_rng(),str(signed),str(pools['neow_draws']),str(pools['card_draws']),str(len(cards)),str(len(pools['curse']))],text=True)
    return cards[int(out.split(',')[0])]


def single(seed,prefix):
    e,s,f=replay(seed,prefix);ids=available(f);choices=[]
    assert f.page=='SINGLE_TRANSFORM_GRID' and len(ids)==len(e._single.rows)
    for aid in ids:
        e,s,f=replay(seed,prefix)
        index=e._single.rows[aid-110];initial=board.deck(f.state.vector);step0=f.engine_steps
        selected=step(s,f,aid)
        assert available(selected)==[172,173]
        back=step(s,selected,173)
        assert back.engine_steps==step0 and back.state.vector==f.state.vector and available(back)==ids
        selected=step(s,back,aid);final=step(s,selected,172)
        survivors=initial[:index]+initial[index+1:]
        # R3's official grid wrapper consumes the unique leave dialogue and returns the settled map.
        assert final.engine_steps==step0+1 and final.state.vector[6]==5
        cards=board.deck(final.state.vector);face=e._source._backend.CARD_IDS[int(cards[-1][0])-1]
        assert cards[:-1]==survivors and len(cards)==len(initial) and face==original_card(seed)
        choices.append(dict(aid=aid,physical_permanent_index=index,removed=initial[index],new_card=face))
    return choices


def matching(seed,prefix):
    observed=[]
    for flip in range(12):
        e,s,f=replay(seed,prefix);initial=board.deck(f.state.vector)
        assert f.page==board.PLAY and available(f)
        physical=faces(e,f);layout=board.read_board(e._raw,e._match_game.attempts)
        center=next(a for a,eid in layout.bindings().items() if eid==81+flip)
        f=step(s,f,center);available(f)
        after=board.read_board(e._raw,e._match_game.attempts);assert after.first==flip and after.card_ids[flip]==physical[2*flip]
        matches=flip%2==0
        target=next(j for j in after.selectable if (physical[2*j]==physical[flip*2])==matches)
        second=next(a for a,eid in after.bindings().items() if eid==81+target)
        f=step(s,f,second);available(f)
        assert board.deck(f.state.vector)==initial+((physical[2*flip],0),)*int(matches)
        observed.append(dict(flip=flip,next=target,matched=matches,added=physical[2*flip] if matches else None))
    return observed


def dropped(seed,prefix):
    e,s,f=replay(seed,prefix);slot=next(i for i in available(f) if 105<=i<110);v=f.state.vector
    before=faces(e,f);f2=step(s,f,slot);w=f2.state.vector
    assert f2.page==f.page and w[:17]==v[:17] and w[17+slot-105]==0 and w[22:112]==v[22:112]
    assert board.deck(w)==board.deck(v) and faces(e,f2)==before and slot not in available(f2)
    return dict(page=f.page,slot=slot-105,old=v[17+slot-105],other_actions=available(f2))


def run(task):
    row,regions=task;seed=row['seed'];entry=row['actions'];e,s,f=replay(seed,[])
    by={r['index']:r for r in regions};types={};anchors={}
    for i,a in enumerate(entry):
        if i in by:
            baseline=by[i]
            assert f.page==baseline['page'] and available(f)==baseline['legal']
            anchors.setdefault(f.page,i)
            types[f.page]=types.get(f.page,0)+1
        f=step(s,f,a)
    assert int(e._source._env.floor)==row['engine_floor']
    assert row['reason']=='loss' and f.done and e._source._env.lost and not e._source._env.won and not any(f.supported_actions)
    result=dict(seed=seed,decision_counts=types,replayed_original_actions=len(entry),same_final_floor=row['engine_floor'],natural_terminal='loss')
    if 'SINGLE_TRANSFORM_GRID' in anchors:result['transforms']=single(seed,entry[:anchors['SINGLE_TRANSFORM_GRID']])
    if board.PLAY in anchors:
        result['flips']=matching(seed,entry[:anchors[board.PLAY]])
        result['discard_branches']=[dropped(seed,entry[:anchors[k]]) for k in (board.INTRO,board.RULES,board.PLAY,board.COMPLETE)]
    return result


def main():
    old=json.loads((HERE/'SURVEY.json').read_text());groups={}
    for row in old['rows']:groups.setdefault(row['seed'],[]).append(row)
    tasks=[(r,groups[r['seed']]) for r in survey.records() if r['seed'] in groups]
    with ProcessPoolExecutor(3) as workers:out=list(workers.map(run,tasks))
    sub=dict(matching_decisions=sum(sum(v for k,v in q['decision_counts'].items() if k.startswith('MATCH_')) for q in out),
             single_decisions=sum(sum(v for k,v in q['decision_counts'].items() if k.startswith('SINGLE_')) for q in out),
             same_actions=sum(q['replayed_original_actions'] for q in out),all_transform_choices=sum(len(q.get('transforms',[])) for q in out),
             board_flip_branches=sum(len(q.get('flips',[])) for q in out),potion_discard_branches=sum(len(q.get('discard_branches',[])) for q in out))
    assert sub['matching_decisions']+sub['single_decisions']==old['decisions']
    obj=dict(development_only=True,base=old['edition'],base_signature=old['signature'],games=len(out),decisions=old['decisions'],**sub,rows=out)
    survey.write(HERE/'RESULT.json',obj);print({k:v for k,v in obj.items() if k!='rows'})

if __name__=='__main__':main()
