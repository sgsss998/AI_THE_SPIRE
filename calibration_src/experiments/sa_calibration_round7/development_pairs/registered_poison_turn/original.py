from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_turn_casualties import original as parent
import json,sys
HERE=Path(__file__).resolve().parent
def fixture():
    return parent.fixture().replace('new WraithFormPower(owner,amount)','new WraithFormPower(owner,-amount)').replace('p.energy.energyMaster=plan.get("energy_master").getAsInt();','p.energy.energyMaster=plan.get("energy_master").getAsInt();p.energy.prep();EnergyPanel.totalCount=plan.get("energy").getAsInt();')
def run(mode):
    o=parent.direct
    def native(seed,label,classes,peer,prepare):
        def setup(root,display):
            opts=prepare(root,display);p=root/'plan';cfg=json.loads(p.read_text())
            if mode=='no_poison':
                actor=cfg['actors'][1];assert actor['id']=='SPIKER' and actor['hp']==4 and actor['powers']['POISON']==5
                del actor['powers']['POISON']
            p.write_text(json.dumps(cfg));return opts
        return o.old.previous.live.run(seed,'spiker-poison-'+mode,classes,peer,setup)
    previous=SimpleNamespace(**dict(vars(o.old.previous),live=SimpleNamespace(run=native)))
    old=SimpleNamespace(**dict(vars(o.old),previous=previous))
    fake=SimpleNamespace(**dict(vars(o),old=old))
    bind(parent.run,direct=fake,HERE=HERE,fixture=fixture)('8112/'+mode)
if __name__=='__main__':
    for k in sys.argv[1:]:run(k)
