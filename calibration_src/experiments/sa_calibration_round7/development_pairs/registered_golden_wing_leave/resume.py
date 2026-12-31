"""Use the game's own Continue command with the exact auto-save produced on random 25's original floor 12."""
from pathlib import Path
from tempfile import TemporaryDirectory
import base64,hashlib,json,sys,zipfile
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import original
from ..natural_act_four.native_resume import run as restore
from ..registered_louse_dagger_turn import native

def run(snapshot,branch):
    blob=snapshot.read_bytes();fingerprint=hashlib.sha256(blob).hexdigest()
    assert fingerprint=='738a152577626f0e78b0e29dc1f9cdd6f5b2000549c194fd54df6029692374d1'
    src=base64.b64decode(blob);data=json.loads(bytes(c^b'key'[i%3] for i,c in enumerate(src)))
    assert (data['seed'],data['floor_num'],data['current_health'],data['max_health'],data['gold'])==(4262438552824864888,12,36,76,76)
    path=native.archive(25)/'ACTIONS.jsonl';rows=[json.loads(x) for x in path.read_bytes().splitlines()]
    expected=rows[231];assert expected['index']==232 and expected['command']=='choose 1'
    def stage(root):
        game,args=restore.vanilla(root)
        restore.compile_sources(root,restore.HERE/'OriginalContinue.java')
        dest=game/'mods/OriginalContinue.jar';cl=root/'spire/resume/OriginalContinue.class'
        meta=dict(modid='r7-original-continue',name='Original Continue',author_list=['R7'],version='1.0.0',sts_version='12-22-2020',mts_version='3.30.3')
        with zipfile.ZipFile(dest,'w') as z:
            z.writestr('ModTheSpire.json',json.dumps(meta));z.write(cl,cl.relative_to(root))
        args.append('mods/'+dest.name);(game/'saves/THE_SILENT.autosave').write_bytes(blob);return game,args
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(prefix=[expected],branch=branch,command=original.ACTIONS[branch],display=display,card=0)))
        return []
    source=Path(native.branch_peer.__file__).read_text()
    start=source.index('            if before is None:');end=source.index("    save('timed_out')",start)
    source=source[:start]+(original.HERE/'peer.inc').read_text()+'\n'+source[end:]
    source=source.replace('pos=0;started=False','pos=0;rows=[];started=True').replace('last=last,rows=[]','last=last,rows=rows')
    with TemporaryDirectory() as tmp:
        peer=Path(tmp)/'peer.py';peer.write_text(source)
        base=native.previous.live
        out=bind(base.run,stage=stage)(data['seed'],'random25-continue-wing-'+branch,[],peer,prepare)
        out.update(driver=original.files.sha(peer),journal=original.files.sha(path),branch=branch,
                original_menu='Continue',original_save_sha256=fingerprint,original_start_step=232,
                continue_control=original.files.sha(restore.HERE/'OriginalContinue.java'))
    assert out['status']=='settled' and out['prefix']==1
    out.pop('before',None);out.pop('after',None);out.pop('last',None)
    original.files.write(original.HERE/f'ORIGINAL_{branch}.json',out)
    print(branch,[(r['screen'],r['belt']) for r in out['rows']],flush=True)
if __name__=='__main__':
    for branch in sys.argv[2:]:run(Path(sys.argv[1]),branch)
