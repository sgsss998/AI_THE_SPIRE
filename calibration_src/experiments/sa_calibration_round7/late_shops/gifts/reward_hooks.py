from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from experiments.common_relic193.pools import core_pools,JAR,ROOT
from experiments.sa_calibration_round6.reference import sha,write,read
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from .. import session as base
HERE=Path(__file__).parent
def run():
    assert sha(JAR)==RETAIL
    compiler,=[x for x in read(ROOT/'native_fixture_work/BUILD.json')['inputs'] if 'ecj-' in x['path']]
    assert sha(Path(compiler['path']))==compiler['sha256']
    java=JAR.parent/'jre/bin/java';cp=f"{JAR}:{JAR.parent/'ModTheSpire.jar'}"
    with TemporaryDirectory() as tmp:
        subprocess.run([java,'-jar',compiler['path'],'-1.8','-nowarn','-proc:none','-cp',cp,'-d',tmp,HERE/'RelicRewards.java'],check=True,capture_output=True)
        result=subprocess.run([java,'-cp',tmp+':'+cp,'RelicRewards',JAR],check=True,capture_output=True,text=True)
    entries={r[1]:(r[2],r[3]=='true') for r in (s.split('\t') for s in result.stdout.splitlines()) if r[0]=='RELIC'}
    ids,_=core_pools();proof={k:dict(id=name,wire=base.stock.relic_id(k),cls=entries[name][0],ordinary=entries[name][1] and name not in ('The Courier','PrismaticShard','Singing Bowl')) for k,name in ids.items() if name in entries}
    game=dump(('shop.ShopScreen','shop.StoreRelic','relics.AbstractRelic'))
    for method in ('onLoseGold()V','onSpendGold()V'):assert game['relics.AbstractRelic'][method]==['0: RETURN']
    discount=next(v for k,v in game['shop.ShopScreen'].items() if k.startswith('applyDiscount('))
    assert sum('MathUtils.round' in i for i in discount)==5 and any('Smiling Mask' in i for i in discount)
    write(HERE/'CARD_RECEIPTS.json',dict(jar=RETAIL,items=proof,missing_names=sorted(set(ids)-set(proof)),discount_method=discount))
if __name__=='__main__':run()
