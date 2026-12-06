from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_turn_casualties import original as parent
import json,sys
HERE=Path(__file__).resolve().parent
STEPS={1826:(170,20,110,172,24),4568:(170,32,0,110,172,1,112,172,32),6058:(170,2,111,172,1)}
def command(a):
    if a==170:return 'end'
    if a==172:return 'confirm'
    if 110<=a<170:return 'choose '+str(a-110)
    return parent.direct.old.cards.command(a)
def run(i):
    saved={};direct=parent.direct;label=str(i)
    def native(seed,test,classes,peer,prepare):
        def setup(root,display):
            opts=prepare(root,display);p=root/'plan';cfg=json.loads(p.read_text())
            cfg['commands']=[*map(command,STEPS[i]),'stop'];cfg['screens']=['HAND_SELECT' if z.startswith(('choose','confirm')) else 'NONE' for z in cfg['commands']]
            p.write_text(json.dumps(cfg));saved.update(cfg);return opts
        return direct.old.previous.live.run(seed,'turn-hand-continuity-'+label,classes,peer,setup)
    fakeold=SimpleNamespace(**dict(vars(direct.old),previous=SimpleNamespace(**dict(vars(direct.old.previous),live=SimpleNamespace(run=native)))))
    fake=SimpleNamespace(**dict(vars(direct),old=fakeold))
    bind(parent.run,direct=fake,HERE=HERE)(label)
    f=HERE/f'ORIGINAL_{i}_present.json';x=direct.survey.d.read(f);x['setup']=saved;direct.survey.d.write(f,x)
if __name__=='__main__':
    for n in sys.argv[1:]:run(int(n))
