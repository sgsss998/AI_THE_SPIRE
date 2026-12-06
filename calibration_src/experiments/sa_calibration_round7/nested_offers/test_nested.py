from dataclasses import replace
from experiments.sa_calibration_round7.nested_offers import candidate,sample
from experiments.sa_calibration_round7.bonfire_colorless.verify import keys,rejected
from experiments.sa_calibration_round7.grids.verify import step
from experiments.sa_calibration_round6.reference import read

def test_public_drink_drop_target_and_stale():
    e,s,_,f=sample.at(candidate);assert keys(f)==[70,105,110,111,112] and not candidate.checks.audit_frame(f)
    for bad in (71,75,106,177):assert rejected(s,f,bad)
    n=step(s,f,70);assert rejected(s,f,105) and rejected(s,n,70) and not candidate.checks.audit_transition(f,70,n)
    cells=list(n.state.vector);cells[3173:3223]=[0]*50
    broken=replace(n,state=replace(n.state,vector=tuple(cells)))
    assert candidate.checks.audit_transition(f,70,broken)

def test_simulator_matrix():
    data=read(sample.HERE/'SIMULATOR.json')
    assert len(data)==16 and {(r['case'][1],r['case'][2]) for r in data if r['case'][0]==70}=={(j,k) for j in range(3) for k in (110,111,112,177)}
    assert all(170 in r['history'][-1]['actions'] for r in data)
    assert all(r['history'][0]['faces']==['Panacea','The Bomb','Violence'] for r in data)
