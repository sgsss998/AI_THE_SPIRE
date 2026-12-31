"""Generate the shop in the original, then buy a specified physical card or relic."""
from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import json
import sys
from experiments.common_relic193.pools import core_pools
from ..event_deck_selection import live
from ..floor_ten_shop import source as former
from .source import HERE,files


def setup(idx,slot):
    path=HERE/f'POSITION_{idx:04}.json';data=files.read(path)
    entry=data['entry'];approach=entry['before']['window'];after=entry['after']['window']
    names=core_pools()[0]
    plan=['open']
    if slot is not None:
        offer,=[o for o in data['shelf']['offers'] if o['slot']==slot]
        assert offer['enabled'] and offer['kind'] in (1,2) and not offer['visible']
        if offer['kind']==1:
            plan.append('buy:'+offer['name'])
        else:
            plan.append('relic:'+names[offer['name']])
    plan.append('leave')
    cfg=dict(seed=str(data['job']['seed']),stats=after['stats'],approach=approach['stats'],
             held=[[names[n],k] for n,k in approach['held']],deck=approach['deck'],belt=approach['belt'],
             position=entry['before']['physical'],plan=plan)
    return path,data,cfg


def run(idx,slot):
    path,data,cfg=setup(idx,slot)
    def prepare(root,display):
        (root/'start').write_text(json.dumps(dict(cfg,display=display)))
        return ['-Dspire.r7.prism='+str(root)]
    template=(former.HERE/'ShardShop.java').read_text()
    java=template.replace('!bank.usedUp','p.hasRelic("MawBank") && !bank.usedUp').replace('bank.counter);','p.hasRelic("MawBank")?bank.counter:-1);')
    start=java.index('            if(p.getRelic("MawBank")==null')
    end=java.index('\n',start)
    java=java[:start]+(HERE/'Inventory.inc').read_text()+java[end:]
    driver=(former.HERE/'peer.py').read_text()
    src="            elif label=='leave':cmd='leave'"
    arg="""            elif label.startswith(('buy:','relic:')):
                key=label.split(':',1)[1]
                family='cards' if label.startswith('buy:') else 'relics'
                items=[i for i in state['shop'][family] if i['id']==key and i['price']<=state['gold']]
                if len(items)!=1:return save('failed',('physical_item',label,state))
                name=items[0]['name'].lower()
                if choices.count(name)!=1:return save('failed',('physical_label',name,state))
                cmd='choose '+str(choices.index(name))"""
    assert src in driver;driver=driver.replace(src,src+'\n'+arg)
    with TemporaryDirectory() as tmp:
        root=Path(tmp);peer=root/'peer.py';peer.write_text(driver)
        jf=root/'ShardShop.java';jf.write_text(java)
        label='visit' if slot is None else f'slot{slot}'
        doc=live.run(data['job']['seed'],f'frontier-shop-{idx}-{label}',[jf],peer,prepare)
        doc.update(position=files.sha(path),peer=files.sha(peer),plan=cfg['plan'],slot=slot,
                   original_java=files.sha(former.HERE/'ShardShop.java'),original_peer=files.sha(former.HERE/'peer.py'))
    dest=HERE/f'RETAIL_{idx:04}_{label}.json.gz'
    dest.write_bytes(gzip.compress(json.dumps(doc).encode(),mtime=0))
    print(idx,label,[(r['label'],r['gold']) for r in doc['rows']],flush=True)

if __name__=='__main__':
    for spec in sys.argv[1:]:
        idx,slot=spec.split(':');run(int(idx),None if slot=='visit' else int(slot))
