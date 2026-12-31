from pathlib import Path
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_liquid_return_family import source,paired,paired_causal
from ..registered_hand_bottle_rules.bark import souls
from . import edition,retail
HERE=Path(__file__).resolve().parent
def check(task):
    def compare(e,f,r,lookup,first):
        diffs,menu=paired.compare(e,f,r,lookup,first)
        flight=souls.decode(f.state.vector)
        if f.pending:
            real=[lookup[x['uuid']] for x in r['witness']['flights'] if x['destination']=='DISCARD_PILE']
            if not(flight==(tuple(real),-1) and 'wait' in r['rights'] and r['screen'] in ('NONE','GRID')):diffs['flight']=[flight,real]
            menu=sorted([*menu,souls.WAIT])
            offered=[i for i,b in enumerate(f.supported_actions) if b]
            if offered==menu:diffs.pop('all_actions',None)
            else:diffs['all_actions']=[offered,menu]
        return diffs,menu
    def read(path):
        return source.files.read(HERE/path.name if path.name.startswith('ORIGINAL_CAUSAL') else path)
    def save(path,doc):
        folder=HERE/'paired'/doc['signature'];folder.mkdir(parents=True,exist_ok=True)
        doc['source']=source.files.sha(HERE/f'ORIGINAL_CAUSAL_{doc["index"]}_{doc["chosen"]}.json')
        source.files.write(folder/path.name,doc)
    src=SimpleNamespace(**dict(vars(source),files=SimpleNamespace(read=read,write=save,sha=source.files.sha)))
    p=SimpleNamespace(**dict(vars(paired),compare=compare))
    return bind(paired_causal.check,edition=edition,source=src,paired=p)(task)
if __name__=='__main__':
    import sys
    with ProcessPoolExecutor(2) as pool:
        for r in pool.map(check,[(int(x.split(':')[0]),int(x.split(':')[1]) if ':' in x else None) for x in sys.argv[1:]]):print(r,flush=True)
