from . import compare,terminal
from .source import HERE,campaign,edition
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from types import SimpleNamespace
def run():
    model=terminal.wrap(edition)
    # The same frozen original and independently replayed sequence are read by both evaluators.
    def store(path,data):
        assert path.name=='TWINS_COMPARE.json'
        campaign.write(HERE/'TWINS_TERMINAL_PAIR.json',dict(data,version=model.interface_signature().state_sha256))
    records=SimpleNamespace(read=campaign.read,sha=campaign.sha,write=store)
    _local_dependencies(compare.run,edition=model,campaign=records)()
if __name__=='__main__':run()
