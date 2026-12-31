"""Follow the original registered strategy beyond the boss reward on the locally checked rule."""
import gzip
import json
from contextlib import contextmanager
from types import SimpleNamespace

from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..calibrated_worker import build
from ..registered_unified_candidate import campaign as prior, edition as base, geometry
from ..registered_timer_runtime import geometry as runtime
from . import candidate
from .source import HERE, OLD, campaign


def parent(module):
    if module is not candidate or candidate.candidate.interface_signature() != module.interface_signature():
        raise ValueError('Unknown rule or candidate')
    return geometry.parent_of(base)


def run():
    adapted = SimpleNamespace(**{k: getattr(geometry, k) for k in
                              ('describe','using','tail','current','signature','smoke_offset')},
                              for_runtime=contextmanager(bind(runtime.for_runtime.__wrapped__, parent_of=parent)))
    old = campaign.read(OLD)
    job = old['job']
    idx, encoded = build(adapted)(job, candidate.__name__, 2000)
    row = json.loads(encoded)
    if (idx != job['index'] or row['actions'][:len(old['actions'])] != old['actions']
            or not row['determinism']['matched'] or row['audited_process_sha256'] != prior.receipt(row,job)
            or len(row['actions']) <= len(old['actions'])):
        raise ValueError('Original route did not progress with reproducible inputs')
    route = HERE / 'ROUTE_1504.json.gz'
    route.write_bytes(gzip.compress(encoded.encode(),mtime=0))
    result = dict(signature=candidate.interface_signature().state_sha256, source=campaign.sha(OLD),
                  job=job, matched_prefix=len(old['actions']), decisions=len(row['actions']), floor=row['engine_floor'],
                  reason=row['reason'], first_partial=row['first_partial'], first_semantic=row['first_semantic'],
                  cause=row['cause'], receipt=row['audited_process_sha256'], archive=campaign.sha(route))
    campaign.write(HERE/'NATURAL.json',result)
    print(idx, result['decisions'], result['floor'], result['reason'], result['cause'], flush=True)


if __name__ == '__main__':
    run()
