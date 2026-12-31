"""Run outstanding retail branches independently, retaining specific failures for diagnosis."""
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from . import other,source

def run(spec):
    i,j,op=spec
    path=source.HERE/f'OTHER_{i}_{j}_{op}.json'
    if path.is_file():return
    try:other.run(i,j,op)
    except Exception as err:
        diag=Path(f'/private/tmp/r7-reward-event-diag-hand-bottle-{i}-{j}-{op}')
        save={'index':i,'slot':j,'op':op,'error':str(err)}
        if diag.is_file():
            text=diag.read_text(errors='replace');first,_,rest=text.partition('\n')
            try:save['state']=json.loads(first)
            except ValueError:pass
            save['log']=rest[-1400:]
        source.campaign.write(source.HERE/f'FAILED_{i}_{j}_{op}.json',save)
        print(i,j,op,'failed',str(err)[-100:],flush=True)
if __name__=='__main__':
    files=sorted(source.HERE.glob('CASE_*.json'))
    jobs=[]
    for f in files:
        c=source.campaign.read(f);i=c['index'];b=c['menu']['belt']
        if 'SmokeBomb' in b:continue
        for slot,n in enumerate(b):
            if n and n!='FairyPotion':jobs.append((i,slot,'use'))
    for spec in [(1050,0,'discard'),(5205,0,'discard'),(2627,0,'discard')]:jobs.append(spec)
    with ProcessPoolExecutor(max_workers=2) as workers:list(workers.map(run,jobs))
