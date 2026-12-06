"""Run the unchanged registered development assignments through the joined edition."""
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..casualty_and_endgame import campaign as prior
from . import cohorts
from .worker import worker

DEFAULT=__package__+'.edition'
HERE=Path(__file__).resolve().parent
files=campaign=prior.files
receipt,geometry,process=prior.receipt,prior.geometry,prior.process
run_job=prior.run_job
SOURCES=('core_entry.py','process_entry.py','map_entry.py','panache_entry.py','edition.py','cohorts.py','campaign.py',
         'worker.py','fixed.py','check_registration.py','smoke.py','natural.py','originals.py','inherited.py','lock.py')
RECEIPTS={
    'casualty_and_endgame/FILES.json':'2b38839319319094c84b581d7b921dfdc94eb13c4dc45ac58ad1551b6e8dde77',
    'joint_reward_stops/CHEST_FILES.json':'f62ab5d0607ba5c59356f597e7b3c4888913a781cf37744f83e7c3b4dc0eb0ae',
    'forge_with_ornithopter/FILES.json':'a189bb0098c4c0f38b087313f6dea647a621cb0e0ecca4b02db3f1d8cf095225',
    'mushroom_statue_loot/FILES.json':'3c733f7e417c4976416be110b3158107243da3365f6a9c688f05e10721e1d761',
}

def environment(name):
    # Run the parent's complete chain of dependency validations on the requested edition.
    report=bind(prior.environment,DEFAULT=DEFAULT)(name)
    hashes=report['runner_sources']
    for name in SOURCES:
        path=HERE/name
        hashes[str(path.relative_to(files.HERE))]=files.sha(path)
    for name,expected in RECEIPTS.items():
        path=HERE.parent/name
        if files.sha(path)!=expected:raise ValueError('Changed release manifest '+name)
        hashes[str(path.relative_to(files.HERE))]=expected
        for rel,digest in files.read(path)['files'].items():
            artifact=path.parent/rel
            if files.sha(artifact)!=digest:raise ValueError('Changed joined input '+str(artifact))
            hashes[str(artifact.relative_to(files.HERE))]=digest
    report['policy_revision']+=', final-charge chest and two verified potion/reward encounters'
    return report

main=bind(prior.main,DEFAULT=DEFAULT,HERE=HERE,cohorts=cohorts,environment=environment,worker=worker)
if __name__=='__main__':main()
