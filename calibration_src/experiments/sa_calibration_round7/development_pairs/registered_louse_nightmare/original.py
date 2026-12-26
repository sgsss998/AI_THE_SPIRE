"""Exercise each physical Nightmare selection on the registered louse position using the existing original-game harness."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_corpse_hand_selection import original as base
import gzip,json,sys
HERE=Path(__file__).resolve().parent
BRANCHES={str(i):[f'choose {i}'] for i in range(4)}
BRANCHES.update(replace=['choose 0','replace 2'],undo=['choose 2','undo 0','choose 3'])
def copy(obj,**changes):return SimpleNamespace(**dict(vars(obj),**changes))
def run(name):
    files=base.survey.d
    def native(seed,label,classes,peer,prepare):
        def setup(root,display):
            args=prepare(root,display);p=root/'plan';cfg=json.loads(p.read_bytes())
            seq=[cfg['commands'][0],*BRANCHES[name],'confirm','stop']
            cfg.update(commands=seq,screens=['NONE',*['HAND_SELECT']*(len(seq)-2),'NONE'])
            p.write_text(json.dumps(cfg));captured.update(cfg)
            return args
        return base.old.previous.live.run(seed,label+'-nightmare-'+name,classes,peer,setup)
    def write(_,doc):
        doc.update(setup=captured,branch=name)
        path=HERE/f'ORIGINAL_{name}.json.gz';path.write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
    captured={}
    prior=copy(base.old,previous=copy(base.old.previous,live=SimpleNamespace(run=native)))
    recorded=copy(base.survey,d=copy(files,write=write))
    bind(base.run,old=prior,survey=recorded)(9266)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,sys.argv[1:] or BRANCHES))
