from time import monotonic,sleep
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_casualty_continuity import original as early,ordered
from . import original
from ..registered_death_inventory_a39 import inventory

ROOT=original.HERE/'later'
TAIL={1826:(3,170),4568:(170,),6058:(21,170)}
def run(i):
    ROOT.mkdir(exist_ok=True)
    signature,route=next((p,j) for p,j,d in inventory.jobs() if j['identity']['job']['index']==i)
    row=route['row'];stop=row['first_partial']['step'];actions=(*early.STEPS[i],*TAIL[i])
    assert tuple(row['actions'][stop-len(actions):stop])==actions
    parents=SimpleNamespace(**dict(vars(early.parent),run=bind(early.parent.run,fixture=ordered.room)))
    bind(early.run,parent=parents,HERE=ROOT,STEPS={i:actions})(i)
    p=ROOT/f'ORIGINAL_{i}_present.json';db=original.capture.d;data=db.read(p)
    data.update(official_source=db.sha(signature),official_stop=stop);db.write(p,data)

if __name__=='__main__':
    from ..registered_death_inventory_a39 import inventory
    limit=monotonic()+2400;end=original.HERE/'energy'
    while not ((end/'ORIGINAL_5809.json').is_file() or (end/'ORIGINAL_5809_diagnostic.txt').is_file()):
        if monotonic()>limit:raise RuntimeError('Previous original engine test is unfinished')
        sleep(4)
    for i in TAIL:
        try:run(i)
        except RuntimeError as ex:
            src=original.Path(str(ex))
            if src.is_file():(ROOT/f'ORIGINAL_{i}_diagnostic.txt').write_bytes(src.read_bytes())
            print('stopped',i,str(ex),flush=True)
