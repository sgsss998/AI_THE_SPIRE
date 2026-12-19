"""Trace the exact callers between an original Mirror payment and choosing a card."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from ..registered_mirror_presentation import original as visual

HERE=Path(__file__).resolve().parent
def run(task,*,words=None,folder=HERE,speech=None):
    case,repeat=task
    parent=visual.original
    with TemporaryDirectory() as tmp:
        bundle=Path(tmp)
        for name in ('MirrorTrace.inc','RelicProcess.java'):
            (bundle/name).write_bytes((parent.HERE/name).read_bytes())
        source=(parent.HERE/'MirrorProcess.java').read_text()
        marker='            AbstractCard c=AbstractDungeon.gridSelectScreen.selectedCards.get(0);'
        assert source.count(marker)==1
        (bundle/'MirrorProcess.java').write_text(source.replace(marker,'            Gap.end();\n'+marker))
        def live(seed,label,java,peer,prepare):
            def stage(root,display):
                props=[*prepare(root,display),'-Dr7.gapJournal='+str(root/'gap')]
                if speech:props.append('-Dr7.speechJournal='+str(root/'speech'))
                return props
            marker="out['purchase']=json.loads((root/'purchase').read_bytes())"
            template=peer.read_text()
            assert template.count(marker)==1
            driver=bundle/'gap_peer.py'
            extra=";out['gap']=json.loads((root/'gap').read_bytes())"
            if speech:extra+=";out['speech']=json.loads((root/'speech').read_bytes())"
            driver.write_text(template.replace(marker,marker+extra))
            return parent.source.live.run(seed,label+'-payment-gap',java+[HERE/'Gap.java']+([speech] if speech else []),driver,stage)
        shop=SimpleNamespace(**dict(vars(parent.source),live=SimpleNamespace(run=live)))
        proxy=SimpleNamespace(**dict(vars(parent),HERE=bundle,source=shop))
        job=shop.files.read(visual.positions.HERE/f'POSITION_{case}.json')['job']
        parent.bind(visual.run,original=proxy)((case,True,repeat),words=words or job['process_rng']['initial_words'],
                          folder=folder,continuous=True)
        doc=visual.json.loads(visual.gzip.decompress((folder/f'TRACE_{case}_{visual.CASES[case]}_1_{repeat}.json.gz').read_bytes()))
        g=doc['gap']
        assert g['before']==doc['purchase']['after'] and g['after']==doc['mirror']['before']
        print('gap',case,repeat,g['calls'],flush=True)

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,[(i,r) for r in (1,2) for i in (4398,4101)]))
