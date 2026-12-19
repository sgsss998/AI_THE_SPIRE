from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import original
from .extended import MORE
def room():
    return original.parent.fixture().replace('p.hand.refreshHandLayout();','java.util.Collections.sort(p.powers);for(AbstractMonster m:room.monsters.monsters)java.util.Collections.sort(m.powers);p.hand.refreshHandLayout();')
def run(i):
    folder=original.HERE/'ordered';folder.mkdir(exist_ok=True)
    parents=SimpleNamespace(**dict(vars(original.parent),run=bind(original.parent.run,fixture=room)))
    path=original.STEPS[i]+MORE.get(i,())
    return bind(original.run,parent=parents,HERE=folder,STEPS={i:path})(i)
if __name__=='__main__':
    import sys
    for i in map(int,sys.argv[1:]):run(i)
