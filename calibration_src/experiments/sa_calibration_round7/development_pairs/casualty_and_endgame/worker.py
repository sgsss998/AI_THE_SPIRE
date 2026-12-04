"""Spawn-safe registered development and fixed-policy jobs, tied to the selected interface."""
def worker(job,name,cap):
    from . import campaign
    if name!=campaign.DEFAULT:raise ValueError('Unregistered merged worker edition')
    return campaign.run_job(job,name,cap)
def fixed_play(task):
    from . import campaign
    from ..combined_hand_and_sear import worker as inherited
    if task[0]!=campaign.DEFAULT:raise ValueError('Unregistered merged fixed-policy edition')
    return inherited.fixed_play(task)
