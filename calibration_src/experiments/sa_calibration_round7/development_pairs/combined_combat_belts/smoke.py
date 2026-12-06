from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import smoke as original
from . import campaign,fixed,acceptance,edition
def run():
    campaign.files.write(campaign.HERE/'ENVIRONMENT.json',campaign.environment(campaign.DEFAULT))
    runner=SimpleNamespace(old=original.fixed.old,fixed_play=fixed.fixed_play)
    bind(original.run,campaign=campaign,fixed=runner,acceptance=acceptance)(edition.__name__,campaign.HERE/'FIXED_SMOKE.json')
if __name__=='__main__':run()
