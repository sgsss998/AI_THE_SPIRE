"""Regression receipts for individual restored game decisions, independent of campaign win rate."""
import pytest
from silent_env.runtime import StaleFrameError
from silent_env.interface import InterfaceMismatch
from experiments.sa_calibration_round7.combat_edges.campaign_stops import box,enemy_turn,verify_match,survey,turn_candidate
from experiments.sa_calibration_round7.combat_edges.campaign_stops.skills import draw_links,session,verify_links
from experiments.sa_calibration_round7.death_family.verify import step


def seed_case(seed):
    return next(r for r in survey.gather() if r['seed']==seed)


def test_thinking_ahead_commits_only_one_selected_hand_card():
    r=seed_case(2000065);e,s,f,n=verify_match.replay(turn_candidate,r)
    assert n==len(r['actions']) and f.page==session.previous.HAND_PAGE
    old=session.previous.cards(e);pick=step(s,f,112)
    assert session.previous.cards(e)==old
    step(s,pick,172);new=session.previous.cards(e)
    assert new[2]==old[2]+(old[0][2],) and new[0]==old[0][:2]+old[0][3:]


def test_secret_technique_records_all_distinct_copies():
    r=seed_case(3000066)
    e,s,f,n=verify_match.replay(turn_candidate,r);assert n==len(r['actions'])
    public=draw_links.project(e,f)
    slots=e._r7_skill_grid[2];before=session.previous.cards(e)[2];v=public.state.vector
    assert len(slots)==len(set(v[2684:2684+len(slots)]))==3
    assert len({before[i][1] for i in slots})==3 and len({before[i][0] for i in slots})==1
    with pytest.raises(StaleFrameError):s.step(110,frame_id='older',action_version=f.action_version)
    step(s,f,111);assert session.previous.cards(e)[0][-1]==before[slots[1]]


def test_different_costs_for_same_name_are_bound_to_the_correct_row():
    assert verify_links.control()['swapped']==(11,12)
    v=[0]*3118;v[1313:1315]=[102,0]
    with pytest.raises(InterfaceMismatch):draw_links.values(tuple(v),((103,7,0,1,1,0,0),),(0,))


def test_big_fish_requires_both_original_upgrades():
    r=seed_case(7000059);e,s,b,_=verify_match.replay(turn_candidate,dict(r,actions=r['actions'][:-1]));f=step(s,b,r['actions'][-1])
    v=b.state.vector;w=f.state.vector
    assert f.page=='EVENT_RESULT' and f.supported_actions[110] and box.event.deck(w)[-1]==(box.event.REGRET,0)
    assert [i for i,(a,b) in enumerate(zip(box.event.deck(v),box.event.deck(w))) if a!=b]==[10,15]
    wrong=list(w);wrong[706+2*10+1]=0
    assert box.result(v,tuple(wrong),r['seed']) is None


@pytest.mark.parametrize('seed,expected,kind',[
    (3665937048039557694,6,'spore'),(4790239287397999150,1,'angry'),(7585157208640538230,6,'curl')])
def test_dead_enemy_does_not_remove_all_actions(seed,expected,kind):
    r=seed_case(seed);e,s,f,n=verify_match.replay(turn_candidate,r)
    assert n==len(r['actions']) and sum(f.supported_actions)==expected
    if kind=='curl':assert f.state.vector[1100]==0 and f.state.vector[1097+enemy_turn.prior.CURL]==12
    if kind=='angry':assert f.state.vector[993+enemy_turn.STATUS['STRENGTH']]==4
    if kind=='spore':assert f.state.vector[enemy_turn.prior.previous.VULN]==2
