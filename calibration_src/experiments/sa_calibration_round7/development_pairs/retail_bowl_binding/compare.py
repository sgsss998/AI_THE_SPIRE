"""Use the same reward binding inside the existing S3652 or combined native adjudicator."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...deep_state.historical_routes.current.build_paths.late_branches.nightmare_state.wide import native_compare as previous
from .controls import wrap


def compose(parent):
    methods=wrap(parent.methods)
    broader=bind(parent.broader,methods=methods)
    raw=bind(parent.raw,broader=broader)
    review=bind(parent.review,raw_comparator=SimpleNamespace(adjudicate=raw))
    adjudicate=bind(parent.adjudicate,previous=SimpleNamespace(adjudicate=review))
    return SimpleNamespace(methods=methods,raw=raw,adjudicate=adjudicate)

registered=compose(previous)
methods,adjudicate=registered.methods,registered.adjudicate
