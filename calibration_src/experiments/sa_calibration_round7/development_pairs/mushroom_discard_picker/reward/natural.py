from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import natural
from . import edition,source
def run():
    original=SimpleNamespace(HERE=source.HERE,SOURCE=source.CASE,campaign=source.campaign)
    document=source.campaign.read(source.CASE)
    sample=dict(job=document['job'],actions=document['inputs'],signature=document['signature'])
    original.campaign=SimpleNamespace(read=lambda path:sample if path==source.CASE else source.campaign.read(path),write=source.campaign.write)
    return bind(natural.run,edition=edition,original=original)()
if __name__=='__main__':run()
