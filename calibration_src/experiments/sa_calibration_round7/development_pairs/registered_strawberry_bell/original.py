import json,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from ..registered_following_bell import original as base
from .source import HERE,files

def run(mode):
    path=HERE/'INPUT_9102.json';data=files.read(path)
    choices=[2,0,1] if mode=='all' else []
    def setup(out,display):
        cfg=dict(data['opening'],display=display,seed=data['job']['seed'],order=choices,warn=mode=='skip',
                 drop_stage='gifts' if mode=='skip' else '')
        (out/'plan').write_text(json.dumps(cfg))
        return ['-Dr7.bell='+str(out)]
    with TemporaryDirectory() as tmp:
        out=Path(tmp);j=out/'BellRoom.java';p=out/'peer.py'
        j.write_text(base.java())
        p.write_text(base.base.replace(base.base.peer(),"misc=obj['misc']","misc=obj['misc'],bottled=obj['bottled']"))
        r=base.base.base.live.run(data['job']['seed'],'fairy-strawberry-bell-'+mode,[j],p,setup)
        r.update(input=files.sha(path),fixture=files.sha(j),controller=files.sha(p),order=choices)
    r.pop('last',None)
    files.write(HERE/f'ORIGINAL_9102_{mode}.json',r)
    print(mode,r['status'],r['rows'][-1]['owned'],flush=True)
if __name__=='__main__':
    for mode in sys.argv[1:]:run(mode)
