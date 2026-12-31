from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..deferred import paired
from .. import source
from . import edition
import traceback

run=bind(paired.run,edition=edition)
if __name__=='__main__':
    errors=[]
    for i in (1739,3416,4847,6908,9363,9743):
        for p in sorted(source.HERE.glob(f'OTHER_{i}_*.json')):
            try:
                result=run(p);source.campaign.write(edition.HERE/p.name.replace('OTHER','PAIR'),result);print(p.name,'matched',flush=True)
            except Exception as exc:
                errors.append(dict(file=p.name,error=traceback.format_exc()));print(p.name,repr(exc),flush=True)
    source.campaign.write(edition.HERE/'COMPARISON_ERRORS.json',errors)
