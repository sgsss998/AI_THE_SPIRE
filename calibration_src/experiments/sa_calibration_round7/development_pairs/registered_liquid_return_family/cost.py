"""Poll the returned card with no gameplay input for two seconds, preserving the early frames."""
import sys
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import source,original,causal_original

def run(i,pos):
    h=source.HERE;peer=h/'cost_peer.py'
    def play(seed,label,classes,ignored,prepare):
        return original.live.run(seed,'cost-'+label,classes,peer,prepare)
    def write(path,doc):
        doc.update(peer=source.files.sha(peer))
        source.files.write(h/f'COST_{i}_{pos}.json',doc)
    src=SimpleNamespace(HERE=h,files=SimpleNamespace(read=source.files.read,write=write,sha=source.files.sha))
    obj=SimpleNamespace(**{k:getattr(original,k) for k in ('run','room','cards')},live=SimpleNamespace(run=play))
    return bind(causal_original.run,original=obj,source=src)((i,pos))

if __name__=='__main__':print(run(1301,4),flush=True)
