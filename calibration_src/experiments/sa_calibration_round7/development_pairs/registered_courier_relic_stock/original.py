"""Buy each omitted relic at the eight registered Courier stores using the original shop."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import gzip,json
from types import SimpleNamespace
from ..registered_shop_acquisitions import original as retail
from ..registered_shop_frontiers import source

HERE=Path(__file__).resolve().parent

def cases():
    survey=source.files.read(source.HERE/'SURVEY.json')
    results=[]
    for summary in survey['rows']:
        if not any(k=='THE_COURIER' for k,_ in summary['held']):continue
        i=summary['index'];doc=source.files.read(source.HERE/f'CASE_{i}.json')
        for offer in doc['missing_physical_offers']:
            if offer['kind']==2:results.append((i,offer['slot']))
    assert len(results)==17 and len({i for i,j in results})==8
    return results

def one(spec):
    i,slot=spec;path=HERE/f'RETAIL_{i}_slot{slot}.json.gz'
    if path.is_file():return
    retail.bind(retail.run,HERE=HERE)(spec)
    doc=json.load(gzip.open(path));before,after=doc['rows'][1:]
    assert before['page']==after['page']=='SHOP_SCREEN' and 'The Courier' in dict(before['relics'])
    assert before['shop']['relics'][slot-7]['id']!=after['shop']['relics'][slot-7]['id']
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(one,cases()))
