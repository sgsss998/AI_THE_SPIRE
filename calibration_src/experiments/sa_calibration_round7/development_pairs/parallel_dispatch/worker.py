"""Importable entry point for multiprocessing on macOS."""
from ..combined_combat_belts import campaign

def worker(job,name,cap):
    return campaign.worker(job,name,cap)
