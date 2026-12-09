"""Bind the audible or silent purchase to the recorded process words at the exact shop boundary."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_shop_acquisitions import streams
from . import original,source

def run(branch,sound,change=None):
    data=source.source.files.read(source.HERE/'PROCESS_AT_SHELF_8735.json')
    first,second=data['words']
    def live(seed,label,java,peer,prepare):
        def stage(root,display):
            return [*prepare(root,display),'-Dr7.relicJournal='+str(root/'relic-process'),'-Dr7.relicWords='+str(first)+','+str(second)]
        text=peer.read_text()
        marker="target.write_text(json.dumps(dict(status=status,error=error,rows=rows,errors=errors,last=diagnostic)));target.replace(root/'result')"
        replacement="""doc=dict(status=status,error=error,rows=rows,errors=errors,last=diagnostic)
        if status=='settled':doc['streams']=json.loads((root/'relic-process').read_bytes())
        target.write_text(json.dumps(doc));target.replace(root/'result')"""
        assert text.count(marker)==1
        with TemporaryDirectory() as temp:
            root=Path(temp);driver=root/'peer.py';driver.write_text(text.replace(marker,replacement))
            fixture=streams.HERE/'RelicProcess.java';code=fixture.read_text()
            if not sound:
                code=code.replace('    static JsonObject receipt;','    static JsonObject receipt; static Map sounds; static Object old;')
                needle='receipt.addProperty("pitch",'
                code=code.replace(needle,'sounds=(Map)f.get(CardCrawlGame.sound);old=sounds.remove("SHOP_PURCHASE");'+needle)
                code=code.replace('receipt.add("after",words());','if(old!=null)sounds.put("SHOP_PURCHASE",old);receipt.add("after",words());')
            jf=root/'RelicProcess.java';jf.write_text(code)
            return original.shop.live.run(seed,label+'-process-'+str(sound),java+[jf],driver,stage)
    with TemporaryDirectory() as temp:
        here=Path(temp);cfg=source.source.files.read(source.HERE/'POSITION_8735.json')
        if change:
            assert branch=='0' and change in ('Strike_G','Defend_G')
            for window in (cfg['entry']['before']['window'],cfg['entry']['after']['window'],cfg['shelf'],cfg['after']):
                window['deck'].remove([change,0])
            cfg['controlled_change']={'origin':data['position'],'removed_one_card':change}
        (here/'POSITION_8735.json').write_bytes((source.HERE/'POSITION_8735.json').read_bytes())
        if change:
            source.source.files.write(here/'POSITION_8735.json',cfg)
            (source.HERE/f'POSITION_CONTROL_{change}.json').write_bytes((here/'POSITION_8735.json').read_bytes())
        src=SimpleNamespace(**dict(vars(source),HERE=here))
        mod=SimpleNamespace(**dict(vars(original.shop),live=SimpleNamespace(run=live)))
        bind(original.run,source=src,shop=mod)(8735,branch)
        path=here/f'ORIGINAL_8735_{branch}.json.gz'
        import gzip,json
        d=json.loads(gzip.decompress(path.read_bytes()));words=d['streams']
        assert words['pitch']==bool(sound) and [int(x) for x in words['before']]==data['words']
        label=f'{branch}_{sound}'+('_without_'+change if change else '')
        dest=source.HERE/f'STORE_PROCESS_8735_{label}.json.gz';dest.write_bytes(path.read_bytes())
        print(branch,sound,words['after'],flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(lambda t:run(*t),[(n,s) for n in ('flower','0') for s in (0,1)]))
