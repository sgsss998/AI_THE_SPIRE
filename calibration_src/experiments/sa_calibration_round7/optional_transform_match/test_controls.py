from dataclasses import replace
import json
from experiments.sa_calibration_round7.optional_transform_match import candidate,session,survey


def open_case(page):
    findings=json.loads((survey.HERE/'SURVEY.json').read_text())['rows']
    first=next(x for x in findings if x['page']==page)
    seed=first['seed'];row=next(r for r in survey.records() if r['seed']==seed)
    engine=survey.old.make_engine();owner=survey.old.make_session(engine);frame=owner.reset(seed)
    for action in row['actions'][:first['index']]:frame=survey.step(owner,frame,action)
    assert frame.policy_mask is None
    return engine,owner,frame


def set_state(frame,index,value):
    values=list(frame.state.vector);values[index]=value
    return replace(frame,state=replace(frame.state,vector=tuple(values)))


def test_transform_unknown_belt_missing_row_and_wrong_identity_stay_partial():
    engine,owner,f=open_case('SINGLE_TRANSFORM_GRID')
    assert session.project(f,engine).policy_mask==f.supported_actions
    assert session.project(set_state(f,17,1),engine).policy_mask is None
    assert session.project(set_state(f,2684,999),engine).policy_mask is None
    mask=list(f.supported_actions);mask[111]=False
    assert session.project(replace(f,supported_actions=tuple(mask)),engine).policy_mask is None
    preview=survey.step(owner,f,111)
    assert session.project(f,engine).policy_mask is None
    assert session.project(preview,engine).policy_mask==preview.supported_actions


def test_matching_table_missing_drop_and_missing_cell_stay_partial():
    engine,owner,f=open_case('MATCH_BOARD')
    assert session.project(f,engine).policy_mask==f.supported_actions
    for action in (105,110):
        mask=list(f.supported_actions);mask[action]=False
        assert session.project(replace(f,supported_actions=tuple(mask)),engine).policy_mask is None
    assert session.project(set_state(f,17,9999),engine).policy_mask is None
    assert session.project(set_state(f,22,96),engine).policy_mask is None


def test_wrong_origin_does_not_gain_a_complete_mask():
    engine,_,f=open_case('MATCH_RULES')
    fake=replace(f,page='UNRELATED')
    assert session.project(fake,engine) is fake
