"""Re-run retained discoveries and both previous 200-game stops with their exact declared process."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from collections import Counter
import json
from . import campaign as runner
from ... import campaign as files,complete_shop_return_and_city as edition
from ..discovery_mechanics import survey
from ..rescore import score
IDS=(654,1073,1143,1363,1562,1585,1620,976,604,1053,1263)
HERE=Path(__file__).resolve().parent
def one(record):
    label,job=record
    _,s=runner.worker(job,edition.__name__,2000)
    row=json.loads(s); result=score(row)
    data=dict(label=label,job=job,version=edition.interface_signature().state_sha256,after=result)
    files.write(HERE/f'REPLAY_{label}.json',data)
    print(label,result['reason'],result['floor'],result['actions'],result['flagged'],flush=True)
    return data
def run():
    rows=[(str(i),files.read(survey.HISTORY/f'{i}.json')['job']) for i in IDS]
    paired=files.read(files.RUNS/'discovery-courier-200-v76/manifest.json')
    for j in paired['jobs']:
        if j['seed'] in (7200920478373047171,3534929343670291421):rows.append(('city-'+str(j['seed']),j))
    assert len(rows)==13 and len({j['seed'] for _,j in rows})==13
    with ProcessPoolExecutor(2) as pool:cases=list(pool.map(one,rows))
    files.write(HERE/'RETAINED.json',dict(edition=edition.__name__,source='previously reported development counterexamples',cases=cases))
if __name__=='__main__':run()
