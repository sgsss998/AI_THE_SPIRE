from pathlib import Path
import json
from dataclasses import replace
from experiments.sa_calibration_round7.bonfire_colorless.mixed_hand import candidate,examples
from experiments.sa_calibration_round7.bonfire_colorless.verify import keys,rejected
from experiments.sa_calibration_round7.grids.verify import step
P=Path(__file__).resolve().parent
def data(name):return json.loads((P/(name+'.json')).read_text())
def test_native_pending_hand_and_grid():
    table=data('NATIVE_GAMBLE_REGEN');a,b,c,second,end=table['potion']
    assert a['physical_selected']==b['physical_selected']==c['physical_selected'] and len(a['physical_selected'])==1
    assert all(x['player_powers']==[] for x in (a,b,c,second)) and ['Regeneration',5] in end['player_powers']
    assert second['state']['screen']=='HAND_SELECT' and second['physical_selected']==[]
    assert all(x['can_use'] and x['can_discard'] for x in a['potion_slots'])
    before,weapon,poisoned,attack,skill,ancient,defend=data('NATIVE_SECRET')['potion']
    assert weapon['grid']==poisoned['grid'] and skill['grid']==ancient['grid']
    assert attack['actual_hand'][-1][0]==weapon['grid'][1][0] and defend['actual_hand'][-1][0]==skill['grid'][0][0]
    assert weapon['powers']==poisoned['powers'] and ['Poison',6] in attack['powers'][1] and ['Poison',6] not in attack['powers'][0]
    assert not ancient['player_powers'] and ['Artifact',1] in defend['player_powers']
    assert weapon['potion_slots'][0]['requires_target'] and not skill['potion_slots'][1]['requires_target']
def test_physical_branch_evidence():
    grid=data('GRID_RESULT');held=data('HELD_RESULT');selected=data('SELECTION_RESULT')
    assert len(grid)==16 and len(held)==4 and len(selected)==20
    assert {(r['bottle'],r['draw_row']) for r in grid if r['step']==37}=={(a,j) for a in (75,80,105) for j in range(4)}
    assert {(r['bottle'],r['draw_row']) for r in grid if r['step']==13}=={(a,j) for a in (71,106) for j in range(2)}
    assert all(r['powers_after'][978-905]==r['powers_before'][978-905]+5 for r in held if r['name']=='REGEN_POTION')
def test_combined_auditor_accepts_real_effect_and_rejects_missing_queue():
    for seed,offset,a,bad in [(4803115612943998049,37,80,85),(4229968304288526184,13,71,70),(410299186149104573,100,70,71),(3464823107139741588,46,70,71)]:
        e,s,f=examples.at(seed,offset,candidate)
        assert not candidate.checks.audit_frame(f) and rejected(s,f,bad)
        after=step(s,f,a);assert rejected(s,f,a)
        assert not candidate.checks.audit_frame(after)
        assert not candidate.checks.audit_transition(f,a,after)
        cells=list(after.state.vector);cells[3173:3223]=[0]*50
        broken=replace(after,state=replace(after.state,vector=tuple(cells)))
        assert candidate.checks.audit_transition(f,a,broken)
