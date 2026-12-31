"""Enter the same original Panache battle using the signed ordinary release and an explicit isolated setup."""
from ....automaton.verify import step
from ....first import CARD
def arrive(edition,ext):
    from types import SimpleNamespace
    from experiments.sa_calibration_round7.deep.entry import prepared
    # The original combat fixture has no shop capture. Use the production recorded-original mode,
    # which explicitly marks the independent shop sound RNG unknown.
    runtime=SimpleNamespace(make_engine=lambda:edition.make_engine(original_sources=()),make_session=edition.make_session)
    e,s,f=prepared(runtime,35,ext.prepare)
    assert f.supported_actions[110],(f.page,f.action_gaps)
    f=step(s,f,110)
    assert tuple(f.state.vector[3:5])==(44,3)
    assert [int(f.state.vector[j]) for j in (993,1045,1097)]==[29,29,29]
    return e,s,f
def hand_action(f,name):
    return next(i for i in range(10) if f.supported_actions[i] and CARD.get(int(f.state.vector[1253+6*i]))==name)
