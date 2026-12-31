import gzip,json
from . import edition
from ..registered_acid_horn_followup import source,natural as original
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
def data():
    initial=source.source()
    previous=json.load(gzip.open(source.HERE/'ROUTE_2651.json.gz'))
    return dict(initial,row=previous)
def run():
    sibling=SimpleNamespace(**dict(vars(source),source=data,HERE=edition.HERE))
    bind(original.run,source=sibling,edition=edition)()
if __name__=='__main__':run()
