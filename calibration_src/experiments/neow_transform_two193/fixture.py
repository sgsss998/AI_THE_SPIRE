"""Use the wallet assertion fixture builder in its own namespace, pinned to two transform cases."""
import argparse
import importlib.util
from pathlib import Path

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
CASES={"gold":("compact_fixture_neow_transform_seed16","transform_loss_gold","G",16),
       "curse":("compact_fixture_neow_transform_seed46","transform_curse","1B",46)}


def local_harness():
    original=PROJECT/'experiments/neow_direct_frontier193/fixture.py'
    spec=importlib.util.spec_from_file_location('transform_fixture_build',original)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.HERE=HERE
    module.CASES=CASES
    return module


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('op',choices=['build','stage'])
    parser.add_argument('--kind',choices=CASES)
    a=parser.parse_args();h=local_harness()
    if a.op=='build':h.build(matched=True)
    else:h.stage(a.kind,matched=True)


def case(kind,matched=True):
    assert matched
    return CASES[kind]
