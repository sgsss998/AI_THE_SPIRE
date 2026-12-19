"""From the 25th actual blank-seed game, test a Strike kill, an idle wait and the other target."""
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import json
import gzip
from ..registered_round22_original.original import native

HERE=Path(__file__).resolve().parent
def run(mode):
    file=HERE/f'ORIGINAL_{mode}.json.gz'
    if file.exists() and json.load(gzip.open(file))['status']=='settled':return
    journal=native.archive(25)/'ACTIONS.jsonl'
    pre=[json.loads(line) for line in journal.read_bytes().splitlines()][:261]
    watch=(native.previous.HERE.parent/'registered_fungi_wait/Observe.java').read_text()
    start=watch.index('        if(ms.size()!=2');end=watch.index('        if(root==null)',start)
    watch=watch[:start]+'''        if(ms.size()!=2||!ms.get(0).id.equals("FungiBeast")||!ms.get(1).id.equals("SpikeSlime_M")||
            !Files.isRegularFile(Paths.get(System.getProperty("r7.fungihold")).resolve("armed")))return;
'''+watch[end:]
    watch=watch.replace('AbstractDungeon.floorNum!=7','AbstractDungeon.floorNum!=14')
    source=(native.branch_peer.__file__)
    template=Path(source).read_text()
    sig=template[template.index('def faces(cards):'):template.index('def run(root):')]
    peer=(HERE.parent/'registered_round22_original/peer.py').read_text().replace('# ORIGINAL_SIGNATURE',sig)
    peer=peer.replace("watch = mode in ('fungus', 'fungus_wait', 'slime_target')","watch = True")
    a=peer.index("            if not states:");b=peer.index("    return save('timeout')",a)
    peer=peer[:a]+(HERE/'branch.inc').read_text()+peer[b:]
    def stage(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=pre,mode=mode,display=display)))
        return ['-Dr7.fungihold='+str(root)]
    with TemporaryDirectory() as temp:
        path=Path(temp);java=path/'Observe.java';java.write_text(watch);driver=path/'peer.py';driver.write_text(peer)
        d=native.previous.live.run(pre[0]['before']['raw']['game_state']['seed'],'random25-'+mode,[java],driver,stage)
        d.update(journal=native.previous.campaign.files.sha(journal),driver=native.previous.campaign.files.sha(driver),
                 observer=native.previous.campaign.files.sha(java),mode=mode)
    assert d['status']=='settled'
    file.write_bytes(gzip.compress(json.dumps(d).encode(),mtime=0))
    print(mode,d['prefix'],[(r['label'],r['frame']) for r in d['states']],flush=True)

if __name__=='__main__':
    with ThreadPoolExecutor(2) as pool:list(pool.map(run,('fast','wait','other')))
