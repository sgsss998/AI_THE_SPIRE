from pathlib import Path
from tempfile import TemporaryDirectory
from ..deep_state.natural.run import HERE as NATURAL,read,write
from ..deep_state.gremlin_leader.verify import at,step
from ..death_family.thief_rewards.observation.build import build
from ..episode import snapshot
from experiments.sa_calibration_round3.fresh.replay import model
from . import candidate,original
from .session import game,oracle,CIRCLET,NECRO,CURSE
HERE=Path(__file__).resolve().parent


def run():
    source=read(NATURAL/'chest_paths/accept-fight-76.json');seed=source['seed'];line=source['actions']
    _,_,old=at(candidate.base,seed,line);assert not any(old.supported_actions)
    trials=[]
    for a in (105,110,171):
        e,s,f=at(candidate,seed,line);v=f.state.vector;initial=model(f,e)
        assert f.policy_mask==f.supported_actions and initial['supported']==[105,110,171]
        m=model(step(s,f,a),e)
        if a==110:assert m['relics']==initial['relics']+[['enchiridion',-1]] and m['deck']==initial['deck']
        elif a==171:assert m['relics']==initial['relics'] and m['page']==5
        else:assert m['potions']==[None,None] and m['relics']==initial['relics']
        trials.append(dict(a=a,after=m['resources'],page=m['page'],relics=m['relics'],belt=m['potions']))
    original.run()
    rows=[]
    with TemporaryDirectory() as tmp:
        probe=build(tmp,HERE/'fixture.cpp','_r7_tome_fixture')
        e,t,final_page=at(candidate,seed,line[:-1])
        rng=probe.rng(e._source._env)
        pre_hp=final_page.state.vector[0]
        declined=step(t,final_page,111)
        assert declined.state.vector[0]==pre_hp-3 and probe.rng(e._source._env)==rng
        assert game.relics(declined.state.vector)==game.relics(final_page.state.vector)
        decline=dict(before=pre_hp,after=declined.state.vector[0],rng_untouched=True,actions=[i for i,b in enumerate(declined.supported_actions) if b])
        from ..event_results.shuffle import murmur
        assert rng==(0,murmur(seed+27),murmur(murmur(seed+27)))
        retail_row=next(row for row in read(HERE/'RETAIL.json')['rows'] if row[:3]==[seed+27,0,0])
        assert retail_row[3]=='Enchiridion'
        for owned,rs,charm in ((0,1,False),(0,2,False),(0,3,False),(3,1,False),(5,1,False),(6,1,False),(6,1,True),(7,1,False),(15,1,False)):
            e,s,f=at(candidate,seed,line[:-2]);src=e._source;previous=src._capture;seen=[]
            def setup():
                if not seen:probe.hold(src._env,owned,rs,charm);seen.append(True)
                return previous()
            src._capture=setup
            try:f=step(s,f,line[-2])
            finally:src._capture=previous
            assert seen
            expected=oracle().compare(rs,0,owned%8)[0]
            before_draw=probe.rng(src._env)
            f=step(s,f,line[-1]);after_draw=probe.rng(src._env);v=f.state.vector
            assert v[322:327]==(2,expected,0,0,0) and after_draw[0]==before_draw[0]+1
            choices=[a for a,b in enumerate(f.supported_actions) if b]
            assert 110 in choices,(owned,rs,expected,choices)
            before_deck=game.deck(v);next_frame=step(s,f,110);w=next_frame.state.vector;after_acquire=probe.rng(src._env)
            assert after_acquire==after_draw and (expected,0 if expected!=CIRCLET else 3 if owned&8 else 2) in game.relics(w)
            if expected==NECRO:assert game.deck(w)==before_deck+(() if charm else ((CURSE,0),))
            else:assert game.deck(w)==before_deck
            rows.append(dict(held=owned,roll=rs,omamori=charm,book=expected,choices=choices,count_before=before_draw[0],
                             count_after_draw=after_draw[0],count_after_acquisition=after_acquire[0],extra_cards=len(game.deck(w))-len(before_deck)))
    write(HERE/'RESULT.json',dict(seed=seed,natural_inputs=len(line),source_file='deep_state/natural/chest_paths/accept-fight-76.json',
         old_actions=0,decline_last_page=decline,original_same_floor_stream=retail_row,branches=trials,retail_draw_cases=240,controlled_settlements=rows,
         hardware='Original retail game code run headlessly for book choice, UI capture boundary; natural trace is a simulator route.'))
    print('Verified original draws and',len(rows),'controlled award paths',flush=True)
if __name__=='__main__':run()
