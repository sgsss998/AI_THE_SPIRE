from pathlib import Path
from tempfile import TemporaryDirectory
import gzip,json,sys
from ..registered_louse_dagger_turn import native as louse
HERE=Path(__file__).resolve().parent
def run(delta):
    assert delta in (0,4)
    file=louse.archive(21)/'ACTIONS.jsonl'
    rows=[json.loads(z) for z in file.read_bytes().splitlines()][:72]
    template=louse.previous.HERE.parent/'registered_fungi_wait/Observe.java'
    source=template.read_text().replace('AbstractDungeon.floorNum!=7','AbstractDungeon.floorNum!=8')
    a=source.index('        if(ms.size()!=2');b=source.index('        frame++;',a)
    source=source[:a]+'''        if(ms.size()!=1||!ms.get(0).id.equals("Lagavulin")||!Files.isRegularFile(Paths.get(System.getProperty("r7.fungihold")).resolve("hold")))return;
        if(root==null){
            if(ms.get(0).currentHealth!=113||ms.get(0).currentBlock!=5||!ms.get(0).intent.name().equals("SLEEP")||ms.get(0).getPower("Metallicize").amount!=8)return;
            root=Paths.get(System.getProperty("r7.fungihold"));timer=AbstractMonster.class.getDeclaredField("deathTimer");timer.setAccessible(true);
            int delta=Integer.getInteger("r7.wakeShield",0);if(delta!=0 && delta!=4)throw new IllegalArgumentException("Unaudited control");
            ms.get(0).currentBlock+=delta;
        }
'''+source[b:]
    def prepare(folder,display):
        (folder/'plan').write_text(json.dumps(dict(prefix=rows,delta=delta,target=0,display=display)))
        return ['-Dr7.fungihold='+str(folder),'-Dr7.wakeShield='+str(delta)]
    with TemporaryDirectory() as t:
        tmp=Path(t);java=tmp/'Observe.java';java.write_text(source)
        peer=tmp/'peer.py';code=(louse.HERE/'louse_peer.py').read_text()
        sig=Path(louse.branch_peer.__file__).read_text().split('def faces(cards):',1)[1].split('\ndef run(root):',1)[0]
        code=code.replace('# SHARED_SIGNATURE','def faces(cards):'+sig).replace("if signature(q)!=signature(seq[-1]['after']['raw']):continue","if not armed and signature(q)!=signature(seq[-1]['after']['raw']):continue")
        code=code.replace("if not (root/'updates').exists():continue","if not (root/'updates').exists() or g['combat_state']['monsters'][0]['block']!=5+cfg['delta']:continue").replace("print('play 3 '+str(target),flush=True)","print('play 5 0',flush=True)")
        peer.write_text(code)
        output=louse.previous.live.run(rows[0]['before']['raw']['game_state']['seed'],'random21-wake-'+str(delta),[java],peer,prepare)
        output.update(source_journal=louse.previous.campaign.files.sha(file),peer=louse.previous.campaign.files.sha(peer),shield=delta)
    (HERE/f'ORIGINAL_shield_{delta}.json.gz').write_bytes(gzip.compress(json.dumps(output).encode(),mtime=0))
    print(delta,output['status'],len(output['phases']),flush=True)
if __name__=='__main__':
    for n in sys.argv[1:]:run(int(n))
