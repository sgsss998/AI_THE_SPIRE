from functools import lru_cache
from tempfile import TemporaryDirectory
from ...death_family.thief_rewards.observation.build import build
from ... import timed_offers
from ..augmenter import candidate as cards
from ...grids.verify import step
from ...bonfire_colorless.verify import keys
from . import sample,candidate,session
@lru_cache
def fixture():
    with TemporaryDirectory() as folder:return build(folder,sample.HERE/'counterfactual.cpp','_r7_wheel_test_pool')
def check(kind):
    code=session.prize.events.relic_id;rid=code(kind);module=candidate.wrap(cards.wrap(timed_offers))
    def change(env):fixture().move_to_front(env,code('TOXIC_EGG'),rid)
    e,s,f=sample.at(module,change)
    if kind=='BOTTLED_TORNADO':
        assert f.page!='WHEEL_PLAY'
        f=step(s,f,110);f=step(s,f,110)
        assert not isinstance(session.reward(e),session.WheelPrize)
        return dict(test=kind,owned=False,page=f.page,legal=keys(f))
    assert f.page=='WHEEL_PLAY'
    for i in range(3):f=step(s,f,110)
    assert f.page=='COMBAT_REWARD' and keys(f)==[110,171] and f.state.vector[323]==rid
    before=session.prize.events.relics(f.state.vector);deck=session.prize.events.deck(f.state.vector)
    f=step(s,f,110);assert session.prize.events.relics(f.state.vector)==before+((rid,0),) and session.prize.events.deck(f.state.vector)==deck
    f=step(s,f,171);assert f.page=='WHEEL_RELIC_LEAVE';f=step(s,f,110);assert f.state.vector[6]==5
    return dict(test=kind,owned=True,page=f.page,menu=[110,171],physical_relic=rid,charge=0,all_old_cards_unchanged=True)
if __name__=='__main__':
    sample.write(sample.HERE/'ALTERNATES.json',[check('KUNAI'),check('BOTTLED_TORNADO')])
