"""Try to distinguish copies of differently scaled Ritual Daggers while the Nightmare power is pending."""
from hashlib import sha256
import json
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round7.death_family.thief_rewards.observation.build import build
from experiments.sa_calibration_round7.deep.entry import prepared
from . import candidate,session
from .port import HERE_OUT
from ...first import write,CARD
from .....endgame_search.tournament import step

def digest(value):
    return sha256(json.dumps(value,separators=(',',':')).encode()).hexdigest()

def run():
    all_frames=[];results=[]
    runtime=SimpleNamespace(make_engine=lambda:candidate.make_engine(original_sources=()),make_session=candidate.make_session)
    with TemporaryDirectory() as tmp:
        initial=build(tmp,HERE_OUT/'entry.cpp','_r7_nightmare_control')
        change=build(tmp,HERE_OUT/'pending.cpp','_r7_nightmare_pending')
        for damage in (400,40):
            e,s,f=prepared(runtime,35,initial.prepare)
            for a in (110,10,20,32,170,1,111,105):f=step(s,f,a)
            source=e._source;capture=source._capture
            def after_confirmation():
                change.dagger(source._env,damage)
                return capture()
            source._capture=after_confirmation
            try:f=step(s,f,172)
            finally:del source._capture
            assert f.supported_actions[170] and session.picker.cards(e)[3][0][6]==damage
            state=f.state.vector;mask=f.supported_actions;all_frames.append((state,mask))
            before_ids={c[1] for group in session.picker.cards(e)[:3] for c in group}
            g=step(s,f,170)
            copies=[list(c) for c in session.picker.cards(e)[0] if c[1] not in before_ids and CARD[c[0]]=='RITUAL_DAGGER']
            assert len(copies)==3 and all(c[6]==damage for c in copies),copies
            results.append(dict(pending_damage=damage,S=digest(state),A=digest(mask),next_S=digest(g.state.vector),
                                 action=170,generated=copies))
    diffs=[i for i,(x,y) in enumerate(zip(all_frames[0][0],all_frames[1][0],strict=True)) if x!=y]
    assert all_frames[0][1]==all_frames[1][1]
    write(HERE_OUT/'PENDING_PAIR.json',dict(edition=candidate.__name__,condition='controlled identical combat with only pending copy specialData varied',
         actions_identical=True,changed_input_positions=diffs,all_fields=len(all_frames[0][0]),
         choice_count=len(all_frames[0][1]),both_cases=results,original_damage_observed=400))
    print('Controlled pending-card pair differing S indices',diffs,flush=True)

if __name__=='__main__':run()
