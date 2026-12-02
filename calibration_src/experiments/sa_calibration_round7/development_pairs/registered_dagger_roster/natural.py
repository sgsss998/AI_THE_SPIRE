import gzip
import json
from . import edition,geometry
from ..calibrated_worker import build
from ..registered_retail_convergence.coordinator import receipt
from ..registered_dagger_boundary import source
from ... import campaign

def run():
    book=campaign.read(source.HERE/'CASE_2069.json')
    i,raw=build(geometry)(book['job'],edition.__name__,2000)
    row=json.loads(raw);old=json.loads(gzip.decompress((source.source.HERE/'ROUTE.json.gz').read_bytes()))
    assert i==2069 and row['determinism']['matched'] and row['actions'][:627]==old['actions'] and len(row['actions'])>627
    path=edition.HERE/'ROUTE_2069.json.gz';path.write_bytes(gzip.compress(raw.encode(),mtime=0))
    report={k:row[k] for k in ('reason','cause','engine_floor','semantic_counts','incomplete_action_sets','first_semantic','first_partial','determinism')}
    report.update(index=i,seed=row['seed'],decisions=len(row['actions']),signature=edition.interface_signature().state_sha256,source=campaign.sha(path))
    report.update(process_receipt=row['audited_process_sha256'],process_receipt_verified=row['audited_process_sha256']==receipt(row,book['job']),matching_registered_prefix=627)
    assert report['process_receipt_verified']
    campaign.write(edition.HERE/'NATURAL_2069.json',report)
    print(i,report['reason'],report['cause'],report['decisions'],report['semantic_counts'],report['incomplete_action_sets'])
if __name__=='__main__':run()
