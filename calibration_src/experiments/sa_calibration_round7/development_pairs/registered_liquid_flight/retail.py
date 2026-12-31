"""Keep the active native Soul UUIDs alongside every causal original decision."""
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_liquid_return_family import soul,source,original,causal_original

HERE=Path(__file__).resolve().parent
def run(task):
    i,j=task
    def save(path,doc):
        doc.update(recorder='native active discard Soul per physical UUID')
        source.files.write(HERE/path.name,doc)
    proxy=SimpleNamespace(HERE=source.HERE,files=SimpleNamespace(read=source.files.read,write=save,sha=source.files.sha))
    live=SimpleNamespace(run=bind(original.run,witness=soul.witness),room=original.room,cards=original.cards,live=original.live)
    return bind(causal_original.run,source=proxy,original=live)(task)
if __name__=='__main__':
    import sys
    with ProcessPoolExecutor(2) as pool:
        for r in pool.map(run,[(int(x.split(':')[0]),int(x.split(':')[1]) if ':' in x else None) for x in sys.argv[1:]]):print(r,flush=True)
