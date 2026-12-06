"""Continue fixed-policy limits under the recorded physical monster geometry."""
from argparse import ArgumentParser
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..native_evidence import continued
from ..deep_state.reptomancer_runner import regression

run=bind(continued.run,regression=regression)
if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('edition')
    run(parser.parse_args().edition)
