from contextlib import contextmanager
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...registered_retail_convergence import geometry as prior
from . import edition
parent_of = bind(prior.parent_of,edition=edition)
for_runtime=contextmanager(bind(prior.prior.for_runtime.__wrapped__,parent_of=parent_of))
describe,using,tail=prior.describe,prior.using,prior.tail
signature,current,smoke_offset=prior.signature,prior.current,prior.smoke_offset
