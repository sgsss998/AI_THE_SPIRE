"""New-width original comparison; the four prior captures have no observed process RNG."""
from importlib import import_module
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....original_offers import paired
from ....deep_state.roster_offers import compare as parent
from ....native_evidence import compare as reviewed
from . import geometry,replay_native
methods=SimpleNamespace(**dict(vars(parent.methods),wall=replay_native))

def raw(folder,edition,dev=False,*,sources=()):
    module=import_module(edition);sig=module.interface_signature()
    def look(name):
        assert name==edition
        return SimpleNamespace(make_engine=lambda:module.make_engine(original_sources=sources),make_session=module.make_session,interface_signature=module.interface_signature)
    run=bind(paired.run,importlib=SimpleNamespace(import_module=look))
    with geometry.using(sig):result=run(folder,edition,dev,methods)
    result['courier_process_evidence']={'available_purchase_snapshots':len(sources),'missing_before_purchase':'unknown; excluded from compared fields'}
    return result

adjudicate=bind(reviewed.adjudicate,raw_comparator=SimpleNamespace(adjudicate=raw))
run=bind(reviewed.run,adjudicate=adjudicate)
