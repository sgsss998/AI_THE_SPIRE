from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json,sys
from ..registered_chaos_casts.capture import archive
from ..registered_guardian_terminal import original as previous
from ..registered_guardian_bash import original as bash
from ..registered_spore_live_menu import branch_peer
HERE=Path(__file__).resolve().parent
ROOT=archive(19)
def guardian_source():
    java=bash.fixture()
    for a,b in [('currentHealth!=13','currentHealth!=7'),('currentBlock!=20','currentBlock!=24'),
                ('m.currentHealth!=119','m.currentHealth!=133'),('delta!=4','delta!=6')]:
        assert java.count(a)==1
        java=java.replace(a,b)
    return java
def write(branch,output):
    p=HERE/f'ORIGINAL_{branch}.json.gz'
    p.write_bytes(gzip.compress(json.dumps(output,ensure_ascii=False).encode(),mtime=0))
    print(branch,output['status'],flush=True)
def guardian(delta):
    assert delta in (0,6)
    file=ROOT/'ACTIONS.jsonl';rows=[json.loads(s) for s in file.read_bytes().splitlines()]
    assert len(rows)==265 and rows[-1]['command']=='end'
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(rows=rows[:-1],target=rows[-1]['before']['raw'],delta=delta,display=display)))
        return ['-Dr7.guardianEnd='+str(root),'-Dr7.guardianExtraHp='+str(delta)]
    signature=(previous.HERE.parent/'registered_fungi_wait/peer.py').read_text().split('def signature(raw):',1)[1].split('\ndef run(root):',1)[0]
    peer=(previous.thief.HERE/'peer.py').read_text().replace('# SHARED_SIGNATURE','def signature(raw):'+signature)
    peer=peer.replace("g['current_hp']!=1+cfg['delta']","g['current_hp']!=7+cfg['delta']").replace("c.get('turn',0)>2","c.get('turn',0)>8")
    with TemporaryDirectory() as t:
        h=Path(t);jr=h/'Guardian.java';jr.write_text(guardian_source());driver=h/'peer.py';driver.write_text(peer)
        out=previous.live.run(rows[-1]['before']['raw']['game_state']['seed'],'random19-bash-'+str(delta),[jr],driver,prepare)
        out.update(journal=previous.campaign.files.sha(file),peer=previous.campaign.files.sha(driver))
    write('guardian_'+str(delta),out)
def louse(target):
    assert target in (0,1,2)
    h=ROOT/'ACTIONS.jsonl';rows=[json.loads(z) for z in h.read_bytes().splitlines()][:150]
    template=previous.HERE.parent/'registered_fungi_wait/Observe.java'
    source=template.read_text().replace('AbstractDungeon.floorNum!=7','AbstractDungeon.floorNum!=12')
    start=source.index('        if(ms.size()!=2');end=source.index('        if(root==null)',start)
    source=source[:start]+'''        if(ms.size()!=3||!ms.get(0).id.equals("FuzzyLouseNormal")||!ms.get(1).id.equals("FuzzyLouseNormal")||
            !ms.get(2).id.equals("FuzzyLouseNormal")||!Files.isRegularFile(Paths.get(System.getProperty("r7.fungihold")).resolve("hold")))return;
'''+source[end:]
    def prepare(folder,display):
        (folder/'plan').write_text(json.dumps(dict(prefix=rows,display=display,target=target)))
        return ['-Dr7.fungihold='+str(folder)]
    with TemporaryDirectory() as t:
        tmp=Path(t);java=tmp/'Observe.java';java.write_text(source)
        peer=tmp/'peer.py';code=(HERE/'louse_peer.py').read_text()
        sig=Path(branch_peer.__file__).read_text().split('def faces(cards):',1)[1].split('\ndef run(root):',1)[0]
        peer.write_text(code.replace('# SHARED_SIGNATURE','def faces(cards):'+sig))
        out=previous.live.run(rows[-1]['before']['raw']['game_state']['seed'],'random19-louse-'+str(target),[java],peer,prepare)
        out.update(source_journal=previous.campaign.files.sha(h),peer=previous.campaign.files.sha(peer),target=target)
    write('louse_'+str(target),out)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        name,v=arg.split('/');(louse if name=='louse' else guardian)(int(v))
