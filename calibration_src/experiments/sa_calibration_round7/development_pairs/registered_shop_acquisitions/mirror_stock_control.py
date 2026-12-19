"""Use each measured post-Mirror stream as the only changed input to an original Courier purchase."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip
import json
from ..registered_shop_frontiers import original as shop,process
from . import original

HERE=original.HERE
INDEX,SLOT=5904,0

def setup(index,slot):
    assert (index,slot)==(INDEX,SLOT)
    path,game,config=shop.setup(index,None)
    offer,=[r for r in game['shelf']['offers'] if r['slot']==slot]
    assert offer['kind']==1 and offer['enabled'] and offer['name']=='Skewer'
    config['plan']=['open','buy:'+offer['name'],'leave']
    return path,game,config

def run(path):
    output=HERE/path.name.replace('MIRROR_TRACE','MIRROR_STOCK')
    if output.exists():return
    doc=json.load(gzip.open(path))
    words=tuple(map(int,doc['mirror']['acquired']))
    with TemporaryDirectory() as folder:
        root=Path(folder)
        for name in ('Inventory.inc',f'POSITION_{INDEX}.json'):
            (root/name).write_bytes((shop.HERE/name).read_bytes())
        code=(shop.HERE/'Sale.java').read_text()
        assert code.count('__0.color!=AbstractCard.CardColor.COLORLESS')==1
        (root/'Sale.java').write_text(code.replace('__0.color!=AbstractCard.CardColor.COLORLESS','__0.color!=AbstractCard.CardColor.GREEN'))
        proxy=SimpleNamespace(**dict(vars(shop),HERE=root,run=original.bind(shop.run,setup=setup)))
        original.bind(process.run,original=proxy)(INDEX,SLOT,words)
        receipt,=root.glob('PROCESS_*.json.gz')
        actual=json.load(gzip.open(receipt))
        assert actual['source']==doc['source'] and actual['sale']['id']=='Skewer'
        assert actual['sale']['before']==doc['mirror']['acquired']
        assert actual['rows'][2]['deck'][-1][0]=='Skewer'
        output.write_bytes(receipt.read_bytes())
        print(path.name,actual['rows'][2]['shop']['cards'][0]['id'],flush=True)

if __name__=='__main__':
    inputs=sorted(HERE.glob('MIRROR_TRACE_*.json.gz'))
    if len(inputs)!=6:raise ValueError('Expected six independent original traces')
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,inputs))
