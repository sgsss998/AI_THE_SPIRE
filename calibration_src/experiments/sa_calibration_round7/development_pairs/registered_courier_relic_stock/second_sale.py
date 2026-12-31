"""Buy a colorless card from the original after each of the three registered relic transactions."""
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from ..registered_shop_frontiers import original as shop,process,sales_audit
from ..registered_shop_acquisitions.original import bind
from . import original

CASES=((1166,9,5),(1166,9,6),(4177,7,5),(4177,9,5),(4177,9,6))

def run(case):
    i,relic,card=case
    out=original.HERE/f'SECOND_{i}_{relic}_{card}.json.gz'
    if out.exists():return
    def setup(index,position):
        assert index==i and position==card
        path,data,cfg=shop.setup(i,relic)
        offer,=[r for r in data['shelf']['offers'] if r['slot']==card]
        cfg['plan'].insert(-1,'buy:'+offer['name'])
        return path,data,cfg
    key=sha256(f'R7 courier sequential {i} {relic} {card}'.encode()).digest()
    words=tuple(int.from_bytes(key[j:j+8],'big') for j in (0,8))
    with TemporaryDirectory() as folder:
        root=Path(folder)
        for name in ('Inventory.inc',f'POSITION_{i}.json','Sale.java'):
            (root/name).write_bytes((shop.HERE/name).read_bytes())
        proxy=SimpleNamespace(**dict(vars(shop),HERE=root,run=bind(shop.run,setup=setup)))
        bind(process.run,original=proxy)(i,card,words)
        receipt,=root.glob('PROCESS_*.json.gz')
        d=json.load(gzip.open(receipt))
        assert d['source']==sales_audit.RETAIL and d['status']=='settled' and len(d['rows'])==5
        after=d['rows'][3]
        assert after['page']=='SHOP_SCREEN' and after['deck'][-1][0]==d['sale']['id']
        assert d['rows'][2]['relics']==after['relics']
        out.write_bytes(receipt.read_bytes())
        print(i,relic,card,d['sale']['id'],after['shop']['cards'][card]['id'],flush=True)

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,CASES))
