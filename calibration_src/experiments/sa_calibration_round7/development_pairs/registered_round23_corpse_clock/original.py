"""Independently replay sample 23 from Neow; no gameplay state is injected."""
import gzip,json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_louse_dagger_turn import native
from ..event_deck_selection import live
from ... import campaign as files
HERE=Path(__file__).resolve().parent

def observer():
    base=(HERE.parent/'registered_fungi_wait/Observe.java').read_text()
    base=base.replace('AbstractDungeon.floorNum!=7','(AbstractDungeon.floorNum!=5 && AbstractDungeon.floorNum!=7)')
    start=base.index('        if(ms.size()!=2');end=base.index('        if(root==null)',start)
    base=base[:start]+'''        Path mark=Paths.get(System.getProperty("r7.fungihold")).resolve("armed");
        if(!Files.isRegularFile(mark))return;
'''+base[end:]
    before=base.index('    static JsonObject powers(')
    native_soul=(HERE.parent/'registered_liquid_return_family/soul.py').read_text()
    method=native_soul.split("probe='''",1)[1].split("'''",1)[0].replace('AbstractRoom room','com.megacrit.cardcrawl.rooms.AbstractRoom room')
    base=base[:before]+method+base[before:]
    base=base.replace('q.add("powers",powers(p));','q.add("flights",flights(AbstractDungeon.getCurrRoom()));q.addProperty("mark",new String(Files.readAllBytes(mark),"UTF-8"));q.add("powers",powers(p));')
    return base

def run(mode):
    journal=native.archive(23)/'ACTIONS.jsonl';seq=[json.loads(x) for x in journal.read_bytes().splitlines()]
    assert len(seq)==132 and [seq[i-1]['command'] for i in (92,113,132)]==['play 2 1','play 1 2','end']
    code=Path(native.branch_peer.__file__).read_text()
    sig=code[code.index('def faces(cards):'):code.index('def run(root):')]
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(rows=seq,display=display,mode=mode)))
        return ['-Dr7.fungihold='+str(root)]
    with TemporaryDirectory() as temp:
        t=Path(temp);java=t/'Observe.java';java.write_text(observer())
        peer=t/'peer.py';peer.write_text((HERE/'peer.py').read_text().replace('# SHARED_SIGNATURE',sig))
        result=live.run(seq[0]['before']['raw']['game_state']['seed'],'clock23-'+mode,[java],peer,prepare)
        result.update(original_journal=files.sha(journal),driver=files.sha(peer),observer=files.sha(java))
    path=HERE/f'ORIGINAL_{mode}.json.gz';path.write_bytes(gzip.compress(json.dumps(result).encode(),mtime=0))
    print(mode,result['status'],result['prefix'],len(result['updates']),list(result['states']),flush=True)
if __name__=='__main__':
    for mode in sys.argv[1:] or ['hold','immediate']:run(mode)
