from dataclasses import dataclass
from experiments.sa_calibration_round7.selection_inventory import audit_costs as audit
@dataclass
class S:vector:tuple
@dataclass
class F:
    state:S
    done:bool=False
    supported_actions:tuple=(False,)*193
def check(card,cost,target=1):
    v=[0]*3323;v[7]=1;v[3223:3233]=[audit.parent.ENUM['CardId'][card]+1,1,0,cost,cost,0,target,2,10,0]
    return audit.audit_frame(F(S(tuple(v))))
def test_correct_curse_and_downstream_checks():
    assert not check('ASCENDERS_BANE',-3)
    assert check('STRIKE_GREEN',-3)
    assert check('ASCENDERS_BANE',-4)
    assert check('ASCENDERS_BANE',-3,8)
