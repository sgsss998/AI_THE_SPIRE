from pathlib import Path
from ..paired import campaign
from . import edition
HERE=Path(__file__).resolve().parent
def run():
    root=HERE.parents[4];aa=HERE.parent
    native=('FixtureAwakened.java','PickerClick.java','peer.py','original.py','empty.json.gz','left.json.gz','right.json.gz','pointer.json.gz','chosen.json.gz')
    code=('session.py','edition.py','branches.py','continue_route.py','test_retain.py','publish.py','BRANCHES.json','REPORT.md')
    files=[HERE/n for n in native+code]+[aa/n for n in ('natural.py','camp-wraith_form.json','camp-wraith_form-first.json','camp-rest.json','camp-rest-first.json','paused-first.json')]
    s=edition.interface_signature()
    campaign.write(HERE/'PUBLISH_REBIRTH.json',dict(entry='experiments.sa_calibration_round7.development_pairs.act_four_edits.rebirth.session.wrap(parent)',signature=s.state_sha256,
        controlled_originals=5,successful_original_paths=4,expected_bridge_rejection=1,ordinary_from_start={'public_steps_before':1278,'public_steps_after':1329,'floor':50,'player_hp':0,'boss_phase':2,'boss_hp':69},files={str(p.relative_to(root)):campaign.sha(p) for p in files}))
if __name__=='__main__':run()
