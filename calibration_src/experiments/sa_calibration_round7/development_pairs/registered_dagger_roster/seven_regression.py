"""Run the new instance hooks on the original 3430-field seven-body historical fixture."""
from collections import Counter
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.reptomancer_seven import verify_edition as old
from ... import campaign
from . import edition,session

def main():
    def make_engine(**kwargs): return session.install_engine(old.edition.make_engine(**kwargs))
    def make_session(engine):
        owner=old.edition.make_session(engine)
        session.install(owner,engine)
        return owner
    module=SimpleNamespace(make_engine=make_engine,make_session=make_session,checks=old.edition.checks)
    result=bind(old.complete_route,edition=module)(old.edition.interface_signature())
    expected=campaign.read(old.HERE/'TIMED_GIFTS.json')
    for key in result:
        import json
        assert json.loads(json.dumps(result[key]))==expected[key],key
    campaign.write(edition.HERE/'SEVEN_REGRESSION.json',dict(
        current_source=edition.interface_signature().state_sha256,original_record=campaign.sha(old.HERE/'TIMED_GIFTS.json'),
        fixture='original 3430/224 signed stack plus the new per-instance hooks',result=result))
    print(result['floor'],result['ending_hp'],result['inputs'])
if __name__=='__main__':main()
