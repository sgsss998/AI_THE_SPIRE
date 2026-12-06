from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ..background_native import after_boss
from .. import targeted_hand_and_cage
from . import runtime,native
from experiments.sa_calibration_round6.reference import write,sha
HERE=Path(__file__).resolve().parent
def run(task):
    game,wide=task;folder=HERE.parent/'background_native/development'/game/'recording'
    if wide:report=native.adjudicate(folder,runtime.__name__)
    else:report=after_boss.compare(folder,targeted_hand_and_cage.__name__)
    return dict(original=game,wide=wide,seed=report['seed'],journal=report['journal_sha256'],inputs=report['original_inputs'],
                compared=report['checked_original_inputs'],first=report['first_problem'],state=report['signature']['state_sha256'],
                physical_bindings=[(r['command'],r['public_action'],r['status']) for r in report['rows']],checks=report['field_group_checks'])
if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:out=list(pool.map(run,[(game,w) for game in ('random01','random02') for w in (False,True)]))
    for a,b in zip(out[::2],out[1::2]):
        assert a['seed']==b['seed'] and a['journal']==b['journal'] and a['inputs']==b['inputs']
        assert a['physical_bindings']==b['physical_bindings'] and a['first']==b['first'],(a['original'],a['first'],b['first'])
    write(HERE/'PAIRED.json',out)
    print([(o['original'],o['wide'],o['inputs'],o['compared'],o['checks']) for o in out])
