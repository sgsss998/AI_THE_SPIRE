from types import SimpleNamespace
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import original
def run():
    def native(seed,label,classes,peer,prepare):
        def setup(root,display):
            opts=prepare(root,display);p=root/'plan';cfg=json.loads(p.read_text())
            cfg['commands']=['play 1','stop'];p.write_text(json.dumps(cfg));return opts
        return original.old.previous.live.run(seed,'living-nob-skill',classes,peer,setup)
    old=SimpleNamespace(**dict(vars(original.old),previous=SimpleNamespace(**dict(vars(original.old.previous),live=SimpleNamespace(run=native)))))
    bind(original.run,old=old)('3401/living_skill')
if __name__=='__main__':run()
