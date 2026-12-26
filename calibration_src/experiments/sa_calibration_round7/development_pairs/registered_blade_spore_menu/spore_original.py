from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from experiments.sa_calibration_round7.development_pairs.registered_corpse_hand_selection import original as base
from experiments.sa_calibration_round7.development_pairs.registered_louse_nightmare.original import copy
import gzip,hashlib,json,sys
ROOT=Path(__file__).resolve().parent
ACTIONS={'initial':'stop','blade':'play 1','block1':'play 2','block2':'play 3','end':'end'}
def run(arg):
    case=json.loads((ROOT/'CASE_334.json').read_bytes())
    captured={}
    def native(seed,label,classes,peer,prepare):
        def setup(root,display):
            args=prepare(root,display)
            plan=root/'plan';cfg=json.loads(plan.read_bytes());ops=[cfg['commands'][0],ACTIONS[arg]]
            if arg!='initial':ops.append('stop')
            cfg.update(commands=ops,screens=['NONE']*len(ops))
            plan.write_text(json.dumps(cfg));captured.update(cfg)
            return args
        return base.old.previous.live.run(seed,label+'-spore-'+arg,classes,peer,setup)
    def save(path,doc):
        doc.update(setup=captured,branch=arg,position=hashlib.sha256((ROOT/'CASE_334.json').read_bytes()).hexdigest())
        (ROOT/f'RETAIL_334_{arg}.json.gz').write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
        print(arg,doc['status'],len(doc['rows']),flush=True)
    prior=copy(base.old,previous=copy(base.old.previous,live=SimpleNamespace(run=native)))
    files=copy(base.survey.d,read=lambda path:case,sha=lambda path:'',write=save)
    bind(base.run,old=prior,survey=copy(base.survey,d=files))(334)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,sys.argv[1:] or ACTIONS))
