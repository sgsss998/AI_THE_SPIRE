"""Verify the new blank-seed original through its natural death, retaining both versions of the comparison."""
from importlib import import_module
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ... import campaign, returned_shop_and_card_identity as edition
from ...late_shops.courier.training import campaign as original,native_episode,gate
from ...ordinary_pairs.reward_inventory.map_return.integration import geometry
from ..v77 import campaign as runner
from . import retail_names
from .verify_originals import HERE

def worker(job,name,cap):
    native=bind(original.witnessed.native_actions,compare=retail_names)
    with geometry.for_runtime(import_module(name)):
        return bind(original.worker,geometry=geometry,trial=runner.trial,transcript=runner.transcript,native_actions=native)(job,name,cap)

def run():
    folder=campaign.HERE/'background_native/development/random06/recording'
    dest=HERE/'originals/random06'
    result=campaign.read(folder/'RESULT.json')
    assert result['status']=='natural_terminal' and campaign.read(folder/'AUTOSAVE_SEED.json')['seed_set'] is False
    retail_names.run(folder,edition.__name__,dest)
    current=campaign.read(dest/'COMPARISON.json')
    assert any(row['index']==51 and 'retail_class' in row for row in current['verified_power_names_and_phases'])
    assert any(row['index']==73 and row.get('original_move')==5 for row in current['verified_power_names_and_phases'])
    with geometry.for_runtime(edition):
        guard=SimpleNamespace(verify_episode=bind(gate.verify_episode,geometry=geometry))
        bind(native_episode.run,edition=edition,HERE=HERE,campaign=SimpleNamespace(worker=worker),geometry=geometry,gate=guard)(6)
    reports=dict(raw=campaign.sha(folder/'COMPARISON.json'),reviewed=campaign.sha(dest/'COMPARISON.json'),episode=campaign.sha(dest/'EPISODE.json'))
    campaign.write(dest/'CHECKS.json',dict(reports=reports,signature=edition.interface_signature().state_sha256,
                   source_checks=current['original_speed_rules'],retained_raw_findings=len(current['previous_findings']),
                   original_objects=current['verified_power_names_and_phases'],deliberately_wrong_amounts_rejected=current['counterexample_checks']))
if __name__=='__main__':
    run()
