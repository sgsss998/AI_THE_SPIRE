"""Observe each restock inside StoreRelic.purchaseRelic, including stock pools and both random streams."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip,json,hashlib
from . import original
from ..registered_shop_acquisitions import streams as parent
from ..registered_shop_acquisitions import original as purchase
from ..registered_shop_frontiers import source

HERE=original.HERE
METHOD="""    static JsonObject shelf(StoreRelic item) throws Exception {
        JsonObject r=new JsonObject();
        Field rf=StoreRelic.class.getDeclaredField("relic");rf.setAccessible(true);
        com.megacrit.cardcrawl.relics.AbstractRelic relic=(com.megacrit.cardcrawl.relics.AbstractRelic)rf.get(item);
        r.addProperty("id",relic.relicId);r.addProperty("tier",relic.tier.name());r.addProperty("base",relic.getPrice());
        r.addProperty("price",item.price);
        Gson gson=new Gson();
        r.add("common",gson.toJsonTree(AbstractDungeon.commonRelicPool));r.add("uncommon",gson.toJsonTree(AbstractDungeon.uncommonRelicPool));
        r.add("rare",gson.toJsonTree(AbstractDungeon.rareRelicPool));r.add("shop",gson.toJsonTree(AbstractDungeon.shopRelicPool));
        return r;
    }
"""

def run(spec, sound=1, trace=False):
    i,slot=spec
    label=('TRACE' if trace else 'PROCESS') if sound else ('TRACE_MUTED' if trace else 'SILENT')
    expected=HERE/f'{label}_{i}_slot{slot}.json.gz'
    if expected.is_file():return
    pos=source.files.read(source.HERE/f'POSITION_{i}.json')
    # Use controlled presentation words while every gameplay stream retains its registered input.
    key=hashlib.sha256(f"Courier:{pos['job']['seed']}:{slot}".encode()).digest()
    words=tuple(int.from_bytes(key[n:n+8],'big') for n in (0,8))
    with TemporaryDirectory() as tmp:
        dest=Path(tmp)
        code=(purchase.HERE/'RelicProcess.java').read_text()
        marker='    public static void Prefix(StoreRelic __instance)'
        code=code.replace(marker,METHOD+marker).replace('void Postfix()','void Postfix(StoreRelic __instance)')
        marker='receipt.add("before",words());';assert code.count(marker)==1
        code=code.replace(marker,marker+'receipt.add("shelf_before",shelf(__instance));')
        marker='receipt.add("after",words());';assert code.count(marker)==1
        code=code.replace(marker,marker+'receipt.add("shelf_after",shelf(__instance));')
        if trace:
            hook=(HERE/'CallTrace.inc').read_text()
            marker='    public static void Prefix(StoreRelic __instance)'
            assert code.count(marker)==1
            code=code.replace(marker,hook+'\n'+marker)
            start='receipt.add("before",words());'
            end='receipt.add("after",words());'
            code=code.replace(start,'startTrace();'+start).replace(end,end+'finishTrace();')
        (dest/'RelicProcess.java').write_text(code)
        purchase.bind(parent.run,HERE=dest)(i,slot,*words,sound=sound)
        prefix='PROCESS' if sound else 'SILENT'
        path=next(dest.glob(f'{prefix}_{i}_*.json.gz'));d=json.load(gzip.open(path))
        assert 'shelf_before' in d['streams'] and 'shelf_after' in d['streams']
        expected.write_bytes(path.read_bytes())
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['trace']:
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda t:run(t[:2],t[2],True),[(1037,8,1),(1037,8,0),(4177,7,1),(4177,7,0)]))
    else:
        with ThreadPoolExecutor(2) as pool:list(pool.map(run,original.cases()))
