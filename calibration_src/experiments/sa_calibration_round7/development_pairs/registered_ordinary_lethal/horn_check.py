from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import capture,horn_reuse as candidate,paired,natural
from types import SimpleNamespace
def run():
    db=capture.survey.d;folder=capture.HERE/'existing_horn';folder.mkdir(exist_ok=True)
    if not (folder/'ORIGINAL_1047_present.json').exists():
        import os
        for k in ('ORIGINAL_1047_present.json','CASE_1047.json'):
            os.link(capture.HERE/k,folder/k)
    library=SimpleNamespace(**dict(vars(capture),HERE=folder))
    bind(paired.check,candidate=candidate,capture=library)('1047')
    geometry=natural.parent.baseline.parent.geometry_for(candidate.runtime,candidate.base.geometry)
    geometry.tail=candidate.base.geometry.tail
    worker=natural.parent.baseline.parent.receipts.build(geometry)
    bind(natural.parent.run,candidate=candidate,capture=library,paired=paired,geometry=geometry,worker=worker)(1047)
if __name__=='__main__':run()
