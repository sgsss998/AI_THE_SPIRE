"""Continue the exact automatically saved ordinary retail run; start from its stored room using real menu Continue."""
import gzip,hashlib,json,shutil,sys,zipfile
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .. import arena,continuation_retail,normal_client
from ....background_native.menu_probe import stage as vanilla
from ....background_native.offscreen_probe import compile_sources
HERE=Path(__file__).resolve().parent
def driver(seed,label,sources,peer,prepare,*,save,offset,peer_override=None):
    def stage(root):
        game,args=vanilla(root)
        _,_,_=compile_sources(root,HERE/'OriginalContinue.java');target=game/'mods/OriginalContinue.jar'
        meta={'modid':'r7-original-continue','name':'Ordinary main menu Continue','author_list':['R7'],'version':'1.0.0','sts_version':'12-22-2020','mts_version':'3.30.3'}
        with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as jar:
            jar.writestr('ModTheSpire.json',json.dumps(meta));file=root/'spire/resume/OriginalContinue.class';jar.write(file,file.relative_to(root))
        args.append('mods/'+target.name)
        blob=gzip.decompress(save.read_bytes());expected=json.loads(save.with_suffix('').with_suffix('.json').read_bytes())
        assert hashlib.sha256(blob).hexdigest()==expected['native_save_sha256'] and expected['fields']['seed']==seed
        (game/'saves/THE_SILENT.autosave').write_bytes(blob)
        return game,args
    def initial(root,display):
        result=prepare(root,display);path=root/'plan';data=json.loads(path.read_bytes());data['offset']=offset
        path.write_text(json.dumps(data));return result
    return bind(normal_client.run,stage=stage)(seed,label,sources,(peer_override or HERE/'resume_peer.py'),initial)
def run(src,tag,save,offset,peer_override=None):
    actual=arena.HERE/'native_checkpoints'/save
    fn=partial(driver,save=actual,offset=offset,peer_override=peer_override)
    rv=bind(continuation_retail.run,live=SimpleNamespace(run=fn))
    rv(src,837,tag)
    describe(tag,actual,offset)
def describe(tag,actual,offset):
    receipt=arena.HERE/f'ORIGINAL_OPEN_991784430_{tag}.json'
    result=json.loads(receipt.read_bytes());source=json.loads(actual.with_suffix('').with_suffix('.json').read_bytes())
    result.update(kind='Continuation via the original main-menu Continue action, using exactly the automatic save previously written by the ordinary original client',original_save=actual.name,original_save_sha256=source['native_save_sha256'],start_index=offset,source_replay=source['replay'],observed_in_this_continuation=result['inputs']-offset)
    arena.write(receipt,result)
if __name__=='__main__':run(*sys.argv[1:4],int(sys.argv[4]))
