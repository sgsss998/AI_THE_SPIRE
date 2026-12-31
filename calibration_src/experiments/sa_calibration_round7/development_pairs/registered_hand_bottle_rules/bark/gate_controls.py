"""Check that forged, missing and out-of-order landing receipts fail the existing training gate."""
from copy import deepcopy
import gzip,json
from . import edition,geometry,receipts
from .. import source
from ....deep_state.roster_offers.gate import verify_extra

def run():
    path=edition.HERE/'ROUTE_524.json.gz'
    row=json.loads(gzip.decompress(path.read_bytes()))
    with geometry.for_runtime(edition),geometry.using(edition.interface_signature()):
        shape=geometry.describe(edition.interface_signature())
        assert all(r['operation']=='wait_discard_landing' for r in row['extended_actions']) and len(row['extended_actions'])==2
        receipts.verify_extra(row,shape,verify_extra)
        def removed(d):d['extended_actions'].pop()
        def wrong_entity(d):d['extended_actions'][0]['remaining']=d['extended_actions'][0]['pending'][:1]
        def duplicate(d):d['extended_actions'][0]['pending']=[5,5]
        def wrong_mark(d):d['extended_actions'][0]['selected']=60
        def no_change(d):d['extended_actions'][0]['after']=d['extended_actions'][0]['source']
        def wrong_operation(d):d['extended_actions'][0]['operation']='wait_escape'
        checks=(removed,wrong_entity,duplicate,wrong_mark,no_change,wrong_operation)
        for check in checks:
            changed=deepcopy(row);check(changed)
            try:receipts.verify_extra(changed,shape,verify_extra)
            except (ValueError,AssertionError,KeyError):continue
            raise AssertionError(check.__name__+' was admitted')
        source.campaign.write(edition.HERE/'RECEIPTS.json',dict(signature=edition.interface_signature().state_sha256,
            route=source.campaign.sha(path),accepted=row['extended_actions'],rejected=[f.__name__ for f in checks]))

if __name__=='__main__':run()
