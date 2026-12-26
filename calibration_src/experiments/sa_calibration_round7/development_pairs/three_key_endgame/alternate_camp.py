"""Replay an alternative physical Act III camp decision from the normal opening."""
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from ...deep_state.historical_routes.current.build_paths.late_branches import preboss
from .source import HERE,EXISTING,campaign,edition
def run(target,name):
    def read(path):return campaign.read(path if path.exists() else EXISTING/path.name)
    return _local_dependencies(preboss.run,HERE_OUT=HERE,read=read,candidate=edition)(target,name)
if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
