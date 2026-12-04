"""Observe the actual retail global and miscellaneous random words at the paid relic boundary."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip
import json
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import original

HERE=original.HERE
source=original.source


def run(index,slot,first,second,sound=1):
    def live(seed,label,java,peer,prepare):
        def stage(root,display):
            return [*prepare(root,display),'-Dr7.relicJournal='+str(root/'relic-process'),
                    '-Dr7.relicWords='+str(first)+','+str(second)]
        text=peer.read_text()
        marker="target.write_text(json.dumps(dict(status=status,error=error,rows=rows,errors=errors,last=diagnostic)));target.replace(root/'result')"
        replacement="""doc=dict(status=status,error=error,rows=rows,errors=errors,last=diagnostic)
        if status=='settled':doc['streams']=json.loads((root/'relic-process').read_bytes())
        target.write_text(json.dumps(doc));target.replace(root/'result')"""
        assert marker in text
        with TemporaryDirectory() as t:
            altered=Path(t)/'peer.py';altered.write_text(text.replace(marker,replacement))
            fixture=HERE/'RelicProcess.java'
            if not sound:
                code=fixture.read_text().replace('    static JsonObject receipt;', '    static JsonObject receipt; static Map sounds; static Object old;')
                text='receipt.addProperty("pitch",'
                assert code.count(text)==1
                code=code.replace(text,'sounds=(Map)f.get(CardCrawlGame.sound);old=sounds.remove("SHOP_PURCHASE");'+text)
                code=code.replace('receipt.add("after",words());','if(old!=null)sounds.put("SHOP_PURCHASE",old);receipt.add("after",words());')
                fixture=Path(t)/'RelicProcess.java'
                fixture.write_text(code)
            return source.live.run(seed,label+'-streams',java+[fixture],altered,stage)
    with TemporaryDirectory() as t:
        out=Path(t)
        (out/'Inventory.inc').write_bytes((source.HERE/'Inventory.inc').read_bytes())
        # Buy a shop relic and stop at its first physical follow-up.
        src=SimpleNamespace(**dict(vars(source),run=source.run,live=SimpleNamespace(run=live)))
        bind(original.run,HERE=out,source=src)((index,slot))
        path=out/f'RETAIL_{index:04}_slot{slot}.json.gz'
        doc=json.load(gzip.open(path))
        assert tuple(map(int,doc['streams']['before']))==(first,second)
        prefix='PROCESS' if sound else 'SILENT'
        (HERE/f'{prefix}_{index:04}_{first}.json.gz').write_bytes(path.read_bytes())
        print(index,doc['streams'],flush=True)

if __name__=='__main__':
    for case in sys.argv[1:]:run(*map(int,case.split(':')))
