"""Measure the original game-wide random source across an actual colorless purchase."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import gzip
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import original

def run(idx,slot,words,pitch=True):
    here=original.HERE
    def probe(seed,label,java,peer,prepare):
        def stage(root,display):
            cfg=prepare(root,display)
            return cfg+['-Dr7.saleLog='+str(root/'sale'),'-Dr7.saleWords='+','.join(map(str,words))]
        src=peer.read_text()
        # Replace the single write with an atomic final write including the sale.
        src=src.replace("target.write_text(json.dumps(dict(status=status,error=error,rows=rows,errors=errors,last=diagnostic)));target.replace(root/'result')",
            """doc=dict(status=status,error=error,rows=rows,errors=errors,last=diagnostic)
        if status=='settled':doc['sale']=json.loads((root/'sale').read_bytes())
        target.write_text(json.dumps(doc));target.replace(root/'result')""")
        assert "doc['sale']" in src
        with TemporaryDirectory() as t:
            new=Path(t)/'peer.py';new.write_text(src)
            source=here/'Sale.java'
            if not pitch:
                src=source.read_text().replace('    static JsonObject row;', '    static JsonObject row; static Map sounds; static Object registered;')
                marker='row.addProperty("sound_registered",'
                assert src.count(marker)==1
                src=src.replace(marker,'sounds=(Map)f.get(CardCrawlGame.sound);registered=sounds.remove("SHOP_PURCHASE");\n        '+marker)
                marker='row.add("after",words());'
                src=src.replace(marker,'if(registered!=null)sounds.put("SHOP_PURCHASE",registered);\n        '+marker)
                source=Path(t)/'Sale.java';source.write_text(src)
            d=original.live.run(seed,label+'-process', [*java,source],new,stage)
            d['process_peer_sha']=original.files.sha(new)
            return d
    # Use a distinct portable evidence directory while reusing the immutable source position.
    with TemporaryDirectory() as t:
        root=Path(t)
        for name in ('Inventory.inc',f'POSITION_{idx:04}.json'):
            (root/name).write_bytes((here/name).read_bytes())
        bind(original.run,HERE=root,live=SimpleNamespace(run=probe))(idx,slot)
        f=root/f'RETAIL_{idx:04}_slot{slot}.json.gz';data=json.load(gzip.open(f))
        assert list(map(int,data['sale']['before']))==list(words)
        name=f'PROCESS_{idx:04}_{slot}_{words[0]}.json.gz'
        if not pitch:name=name.replace('PROCESS_','SILENT_')
        (here/name).write_bytes(f.read_bytes())
        print(name,data['sale']['after'],flush=True)

if __name__=='__main__':
    import sys
    for case in sys.argv[1:]:
        i,s,a,b,*sound=map(int,case.split(':'));run(i,s,(a,b),bool(sound[0]) if sound else True)
