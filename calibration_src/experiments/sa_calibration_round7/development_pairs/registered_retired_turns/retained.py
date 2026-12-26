"""Continue a turn-ended hand prompt in the retail game and capture each choice."""
from time import monotonic, sleep
from . import later
from .original import HERE
from ..registered_casualty_continuity import original as early,ordered
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from types import SimpleNamespace

ROOT=HERE/'retained'
def run():
    last=later.ROOT
    deadline=monotonic()+1800
    while not any(last.glob('ORIGINAL_6058*')):
        if monotonic()>deadline:raise TimeoutError('Waiting for the preceding original case to complete')
        sleep(5)
    ROOT.mkdir(exist_ok=True)
    i=1826
    choices=(*early.STEPS[i],*later.TAIL[i],110,172)
    parents=SimpleNamespace(**dict(vars(early.parent),run=bind(early.parent.run,fixture=ordered.room)))
    try:bind(early.run,parent=parents,HERE=ROOT,STEPS={i:choices})(i)
    except RuntimeError as ex:
        src=HERE.__class__(str(ex))
        if src.is_file():(ROOT/f'ORIGINAL_{i}_diagnostic.txt').write_bytes(src.read_bytes())
        raise
    record=ROOT/f'ORIGINAL_{i}_present.json';db=early.parent.direct.survey.d;doc=db.read(record)
    src,job,_=next(t for t in later.inventory.jobs() if t[1]['identity']['job']['index']==i)
    doc.update(official_source=db.sha(src),official_stop=job['row']['first_partial']['step'],additional_choices=list(choices[-2:]))
    db.write(record,doc)
if __name__=='__main__':run()
