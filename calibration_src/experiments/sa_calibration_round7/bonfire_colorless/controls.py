"""Compare every original colorless reward to a physical simulator commit, in a declared fixture."""
from dataclasses import replace
from experiments.action193_grid.session import audit_fixture
from experiments.hand_binding_v3.model_env import _model_frame
from experiments.sa_calibration_round6.reference import read,write
from experiments.wing_removal_640.session import current_deck
from .. import targeted_hand_and_cage as parent
from ..grids.verify import step
from . import candidate
from .verify import HERE,keys,march

def fixture(card,upgraded):
    from experiments.action193_grid.session import witness
    env=audit_fixture().make([('AscendersBane',0),('Strike_G',0),(card,upgraded)],'bonfire',8,9,66,15,[])
    before=tuple(env.observe())
    rows=witness().describe(env)['rows']
    assert len(rows)==2 and tuple(rows[-1][1:])==(bool(upgraded),2)
    assert env.is_valid(82) and env.step(82)
    post=tuple(env.observe())
    assert post[6]==5 and post[2]==15 and post[22]==2 and post[706:710]==before[706:710] and not post[710]
    return tuple(map(int,post[:2]))

def run():
    original=read(HERE/'ORIGINAL.json')['cases']
    natural=read(HERE/'COUNTEREXAMPLE.json')['after']['checks']
    for actual,record in zip(original[:13],natural,strict=True):
        assert (actual['confirmed_card'],actual['confirmed_position'],actual['after_hp'])==(record['card'],record['deck_position'],record['hp'])
    e,s,f=march(parent)
    src=e._source
    src.previous_origin='map'
    try:
        from .session import examine
        base=src._current;page=src.grid_page
        assert examine(e,base,page)
        assert examine(e,base,replace(page,source_kind='living_wall')) is None
        assert examine(e,base,replace(page,grid=replace(page.grid,options=tuple(reversed(page.grid.options))))) is None
        vals=list(base.raw_base);vals[17]=1
        assert examine(e,replace(base,raw_base=tuple(vals)),page) is None
        assert examine(e,base,replace(page,allowed=tuple(range(13)))) is None
    finally:src.previous_origin=None
    receipts=[]
    for r in original[13:-1]:
        name=r['confirmed_card']
        for level in (0,1):
            result=fixture(name,level)
            assert list(result)==r['after_hp']
            receipts.append(dict(card=name,upgrades=level,after_hp=result,original=r['case']))
    assert len(receipts)==70
    write(HERE/'TARGETED.json',dict(checked_natural_pairs=len(natural),simulator_scope='physical engine branches with declared two-card offering lists',mixed_piles=receipts,
        original_exclusions=original[-1],refused=['wrong source','wrong physical order','unbound capture','unknown legacy row contract']))
    print(len(natural),len(receipts))
if __name__=='__main__':run()
