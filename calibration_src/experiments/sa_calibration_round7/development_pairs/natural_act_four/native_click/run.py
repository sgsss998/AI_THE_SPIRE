"""Restore the original automatic checkpoint and submit enemy-targeting cards by the retail player's ordinary click method."""
from functools import partial
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import zipfile
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....background_native.offscreen_probe import compile_sources
from .. import arena, victory_retail
from ..native_resume import run as saved

HERE = Path(__file__).resolve().parent


def run(tag='native-card-click'):
    audit = HERE / (tag+'.tsv')
    if audit.exists():raise FileExistsError(audit)
    def stage(root):
        game,args=saved.vanilla(root)
        compile_sources(root,HERE/'ClickTarget.java')
        name='NativePhysicalClick.jar';target=game/'mods'/name
        meta=dict(modid='r7-ordinary-player-click',name='Ordinary player card use',author_list=['R7'],version='1.0.0',sts_version='12-22-2020',mts_version='3.30.3',dependencies=['CommunicationMod'])
        with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as jar:
            jar.writestr('ModTheSpire.json',json.dumps(meta));cls=root/'spire/physicalclick/ClickTarget.class';jar.write(cls,cls.relative_to(root))
        args.insert(1,'-Dr7.click.audit='+str(audit));args.append('mods/'+name)
        return game,args
    source=arena.HERE/'native_checkpoints/act-four-door-f55-111.autosave.gz'
    driver=bind(saved.driver,vanilla=stage)
    fn=partial(driver,save=source,offset=774,peer_override=HERE/'clicked_peer.py')
    replay=bind(victory_retail.run,live=SimpleNamespace(run=fn))
    replay('ACT4_FURTHEST.json',837,tag)
    saved.describe(tag,source,774)

if __name__=='__main__':run(*sys.argv[1:])
