from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..unified_physical_calibration import batch_results as baseline
from . import campaign,edition,fixed

def run():
    report=bind(baseline.fixed_results,edition=edition,campaign=campaign,fixed=fixed)()
    assert report['outcomes']=={'loss':704} and not report['issues']
    return report
if __name__=='__main__':run()
