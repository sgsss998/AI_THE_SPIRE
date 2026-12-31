"""Measure sending end, retaining one card or explicitly retaining none in the original engine."""
from pathlib import Path
from time import monotonic,sleep
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_casualty_continuity import original as early,ordered
from ..registered_retired_turns import later
from ..registered_split_skill_discard import source as prior
HERE=Path(__file__).resolve().parent
def run():
    deadline=monotonic()+2400
    while not any(prior.HERE.glob('ORIGINAL_6545*')):
        if monotonic()>deadline:raise TimeoutError('Previous real game is still active')
        sleep(5)
    i=1826;parents=SimpleNamespace(**dict(vars(early.parent),run=bind(early.parent.run,fixture=ordered.room)))
    path=(*early.STEPS[i],*later.TAIL[i],172)
    bind(early.run,parent=parents,HERE=HERE,STEPS={i:path})(i)
    p=HERE/f'ORIGINAL_{i}_present.json';db=early.parent.direct.survey.d;doc=db.read(p)
    src,job,_=next(t for t in later.inventory.jobs() if t[1]['identity']['job']['index']==i)
    doc.update(official_source=db.sha(src),official_stop=job['row']['first_partial']['step'],additional_choices=[172])
    db.write(p,doc)
if __name__=='__main__':run()
