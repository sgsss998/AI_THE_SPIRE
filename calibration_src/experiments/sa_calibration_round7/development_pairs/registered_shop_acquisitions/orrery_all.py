"""Individually claim every card offered by the two original Orreries."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import json,gzip
from . import claim,city_shop,cauldron_pairs as paired,orrery_pairs as pairs,orrery_candidate as edition,orrery

HERE=paired.HERE

def name(i,g,j):
    return ('CITY_' if i==7039 else '')+f'CLAIM_{i}_{g}_{j}.json.gz'

def capture(spec):
    i,g,j=spec;dest=HERE/name(i,g,j)
    if dest.is_file():return
    if i==5265:claim.run(i,g,j);return
    proxy,prob=city_shop.configured()
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        city_shop.bind(claim.run,HERE=folder,source=proxy)(i,g,j)
        p=folder/f'CLAIM_{i}_{g}_{j}.json.gz';doc=json.load(gzip.open(p))
        assert all(r['physical']['upgrade_chance']==float(prob) for r in doc['rows'])
        dest.write_bytes(p.read_bytes())

def compare(spec):
    i,g,j=spec;file=name(i,g,j)
    doc=paired.native(file,i);before,offer,card,outcome=doc['rows'][1:]
    e,s,f,a,_=paired.purchase(edition,i);paired.assets(e,f,before)
    f=paired.source.step(s,f,a);pairs.reward(e,f,offer);initial=orrery.groups(e._source._env)
    assert len(initial)==5 and offer['cmd']==f'choose {g}' and card['cmd']==f'choose {j}'
    f=paired.source.step(s,f,110+g);choices=pairs.face(e,f,card)
    nxt=paired.source.step(s,f,110+j);pairs.reward(e,nxt,outcome)
    assert not edition.checks.audit_frame(nxt) and not edition.checks.audit_transition(f,110+j,nxt)
    assert orrery.groups(e._source._env)==initial[:g]+initial[g+1:] and outcome['deck'][:-1]==card['deck']
    assert outcome['deck'][-1][:2]==choices[j] and outcome['deck'][-1][2] not in {c[2] for c in card['deck']}
    return dict(case=i,bundle=g,choice=j,card=choices[j],gold=outcome['gold'],receipt=paired.source.files.sha(HERE/file))

def run():
    specs=[(i,g,j) for i,width in [(5265,1),(7039,3)] for g in range(5) for j in range(width)]
    with ThreadPoolExecutor(2) as workers: list(workers.map(capture,specs))
    results=[compare(x) for x in specs]
    paired.source.files.write(HERE/'ORRERY_ALL_CLAIMS.json',dict(signature=edition.interface_signature().state_sha256,cases=results))
    print('Verified every one of the 20 original choices',flush=True)
if __name__=='__main__':run()
