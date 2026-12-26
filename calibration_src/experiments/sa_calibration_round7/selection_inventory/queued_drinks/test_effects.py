from dataclasses import replace
from types import SimpleNamespace
from experiments.sa_calibration_round7.selection_inventory.queued_drinks import audit

def frame(wire,ranks):
    values=[0]*3323
    values[7]=1;values[905]=2;values[17]=wire;values[3174:3174+len(ranks)]=ranks
    return SimpleNamespace(state=SimpleNamespace(vector=tuple(values)),page='DELEGATED',done=False,supported_actions=(False,)*193)

def test_two_effects_keep_both_distinct_even_if_first_has_resolved():
    from dataclasses import make_dataclass
    state=make_dataclass('State',[('vector',tuple)])
    view=make_dataclass('Frame',[('state',object),('page',str),('done',bool),('supported_actions',tuple)])
    def wrap(f):return view(state(f.state.vector),f.page,f.done,f.supported_actions)
    flip=next(w for w,n in audit.WIRES.items() if n=='FLEX_POTION')
    start=wrap(frame(flip,[]));finish=wrap(frame(0,[flip*6,flip*6+1]))
    assert not audit.audit_frame(finish) and not audit.audit_transition(start,70,finish)
    wrong=wrap(frame(0,[flip*6,flip*6]))
    assert audit.audit_transition(start,70,wrong)[0]['kind']=='ordinary_held_potion_queue'
    lone=wrap(frame(0,[flip*6+1]));assert not audit.audit_frame(lone)
