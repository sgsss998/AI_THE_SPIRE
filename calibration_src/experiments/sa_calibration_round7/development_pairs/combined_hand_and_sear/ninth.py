"""Retain the literal original comparison; separately remeasure outcomes, actor powers and repeated original inputs."""
from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..card_instances_fresh import outcomes,repeat_outcomes,living_powers
from . import campaign,edition

def run(folder):
    observer=SimpleNamespace(HERE=folder)
    bind(outcomes.test,edition=edition,observer=observer)(9)
    bind(living_powers.run,edition=edition,observer=observer)()
    bind(repeat_outcomes.run,observer=observer)()
    files=campaign.files
    ref=outcomes.observer.HERE
    effects=files.read(folder/'OUTCOMES_9.json');powers=files.read(folder/'LIVING_POWERS_9.json')
    repeat=files.read(folder/'RETAIL_REPEAT_9.json')
    for name,current in [('OUTCOMES_9.json',effects),('LIVING_POWERS_9.json',powers)]:
        before=files.read(ref/name);assert current['signature']==edition.interface_signature().state_sha256
        now={k:v for k,v in current.items() if k not in ('edition','signature')}
        assert now=={k:v for k,v in before.items() if k not in ('edition','signature')},list(now)
    assert repeat==files.read(ref/'RETAIL_REPEAT_9.json') and not repeat['different_commands'] and not repeat['core_differences']
    result=dict(edition=edition.__name__,signature=edition.interface_signature().metadata(),journal=effects['journal'],
                original_files={n:files.sha(ref/n) for n in ('OUTCOMES_9.json','LIVING_POWERS_9.json','RETAIL_REPEAT_9.json')},
                remeasured_files={n:files.sha(folder/n) for n in ('OUTCOMES_9.json','LIVING_POWERS_9.json','RETAIL_REPEAT_9.json')})
    files.write(folder/'NINTH_AUDIT.json',result)
    return result
if __name__=='__main__':run(campaign.HERE)
