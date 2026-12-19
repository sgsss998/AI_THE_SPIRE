"""Verify the inherited bottled power while the real Calling Bell generates Mango."""
import sys
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_following_bell import original as old
from .source import HERE

def java():
    code=old.java()
    for old_string,new_string in [('BottledLightning','BottledTornado'),('Bottled Lightning','Bottled Tornado'),
        ('inBottleLightning','inBottleTornado'),('CardType.SKILL','CardType.POWER')]:
        code=code.replace(old_string,new_string)
    return code
def one(mode):
    # The existing controller discards the first real belt slot on the skip branch for number 2267.
    # Keep the actual 6170 source and give this fixture its own explicit discard stage.
    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory
    path=HERE/'INPUT_6170.json';d=old.files.read(path);order=[2,0,1] if mode=='all' else []
    def setup(root,display):
        cfg=dict(d['opening'],display=display,seed=d['job']['seed'],order=order,warn=mode=='skip',drop_stage='gifts' if mode=='skip' else '')
        (root/'plan').write_text(json.dumps(cfg));return ['-Dr7.bell='+str(root)]
    with TemporaryDirectory() as tmp:
        folder=Path(tmp);fixture=folder/'BellRoom.java';fixture.write_text(java());controller=folder/'peer.py'
        controller.write_text(old.base.replace(old.base.peer(),"misc=obj['misc']","misc=obj['misc'],bottled=obj['bottled']"))
        out=old.base.base.live.run(d['job']['seed'],'mango-bell-'+mode,[fixture],controller,setup)
        out.update(input=old.files.sha(path),fixture=old.files.sha(fixture),controller=old.files.sha(controller),order=order)
    out.pop('last',None);old.files.write(HERE/f'ORIGINAL_6170_{mode}.json',out)
    print(mode,out['status'],len(out['rows']),flush=True)
if __name__=='__main__':
    for mode in sys.argv[1:]:one(mode)
