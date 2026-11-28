import pytest
from experiments.sa_calibration_round6.reference import read
from experiments.sa_calibration_round7.event_rewards import retail,verify,verify_gifts,gifts,gift_candidate
from experiments.sa_calibration_round7.wall.verify import step,legal


@pytest.mark.parametrize('row',read(verify.HERE/'PROBES.json'),ids=lambda x:x['event']+str(x['actions'][-1]))
def test_event_loot_preserves_order_capacity_and_real_proceed(row):
    assert verify.replay(row)['resolved']


@pytest.mark.parametrize('seed,fixture',[(31,'compact_fixture_neow_bell_seed31'),(1000036,'compact_fixture_neow_tinyhouse_seed1000036')])
def test_entire_original_gift_journal(seed,fixture):
    result=retail.journal(seed,fixture)
    assert result['checkpoints'][-1]['page']=='MAP'


def test_bell_requires_confirmation_before_showing_three_relics():
    e=gift_candidate.make_engine()
    g=gift_candidate.make_session(e)
    f=g.reset(31);f=step(g,f,110);f=step(g,f,113)
    assert legal(f)==[172] and f.state.vector[22]==13 and f.state.vector[6]==4
    confirmed=step(g,f,172)
    assert confirmed.state.vector[22]==14 and confirmed.engine_steps==f.engine_steps
    with pytest.raises(Exception,match='tale|xpired|urrent|changed'):
        step(g,f,172)


def test_tiny_house_validates_physical_upgrade_position():
    g=gift_candidate.make_session()
    f=g.reset(1000036);f=step(g,f,110);w=step(g,f,113)
    from dataclasses import replace
    v=list(w.state.vector); assert v[707+12]==1
    v[707+12]=0;v[707+14]=1
    assert verify_gift(f,w,1000036)==gifts.HOUSE
    assert verify_gift(f,replace(w,state=replace(w.state,vector=tuple(v))),1000036) is None


def verify_gift(before,after,seed):
    return gifts.is_gift(before,after,84,seed)
