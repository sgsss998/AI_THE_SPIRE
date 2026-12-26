"""Importable multiprocessing entry points for the registered development and fixed jobs."""
def worker(job,name,cap):
    from . import campaign
    return campaign.run_job(job,name,cap)
def fixed_play(task):
    from ..combined_combat_belts import fixed
    return fixed.fixed_play(task)
