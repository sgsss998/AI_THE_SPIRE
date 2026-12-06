from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.treasure_claims import candidate,original,sources,verify
from experiments.sa_calibration_round7.death_family.verify import to,step
from experiments.sa_calibration_round7.event_results.session import deck,relics


def test_original_war_paint_roll_and_egg_preview():
    receipt=original.run()
    assert receipt['executed']['PAINT'][0]=='7,12'
    assert receipt['executed']['PREVIEW']==['1','0','0']
    assert receipt['executed']['PICK']==['1']


def test_war_paint_and_its_alternative_key():
    _,row=next(job for job in sources.runs() if job[1]['seed']==8292781038578945733)
    for kind in (2,5):
        _,session,f=to(candidate,row['seed'],row['actions']);v=f.state.vector
        assert f.policy_mask==f.supported_actions and not f.action_gaps
        f=step(session,f,verify.options(f)[kind]);w=f.state.vector
        assert not {2,5}.intersection(verify.options(f)) and w[14]==int(kind==5)
        assert [i for i,(x,y) in enumerate(zip(deck(v),deck(w))) if x!=y]==([7,12] if kind==2 else [])
        assert len(relics(w))==len(relics(v))+int(kind==2)


def test_no_second_key_and_act_two_linked_key():
    for path,row in sources.runs():
        if row['seed'] not in (7701612588646641355,54072728):continue
        _,session,frame=to(candidate,row['seed'],row['actions'])
        assert not frame.action_gaps and frame.policy_mask==frame.supported_actions
        assert set(verify.options(frame))==({2,4} if row['seed']==7701612588646641355 else {2,4,5})
        gold=frame.state.vector[2]
        frame=step(session,frame,171)
        assert frame.state.vector[6]==5 and frame.state.vector[2]==gold
