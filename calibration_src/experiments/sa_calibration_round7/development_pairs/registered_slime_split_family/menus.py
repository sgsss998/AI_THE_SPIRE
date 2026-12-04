"""Read all original card/target and potion choices for a selected native split case."""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from . import original

def run(task):
    h=original.HERE
    peer=h/('retain_peer.py' if task[0]==5691 else 'menu_peer.py')
    folder=h/'menus';folder.mkdir(exist_ok=True)
    def call(seed,label,sources,old,prepare):
        submitted={}
        if task[0] in (1165,5577,5691):
            sources=[*sources,h/'RestoreRelics.java']
        def setup(root,display):
            opts=prepare(root,display)
            cfg=json.loads((root/'plan').read_bytes())
            if task[0]==5577:
                cfg['cards_played']=original.campaign.files.read(h/'NORMALITY.json')['cards_played']
            if task[0]==5691:
                cfg.update(retain_count=1,commands=['end','choose 0','confirm'])
            (root/'plan').write_text(json.dumps(cfg))
            submitted.update(cfg)
            return opts
        doc=original.live.run(seed,'menu-'+label,sources,peer,setup)
        doc.update(menu_peer=original.campaign.files.sha(peer),submitted_setup=submitted)
        return doc
    def store(path,obj):
        if 'submitted_setup' in obj:
            obj['inputs']=obj.pop('submitted_setup')
        original.campaign.files.write(folder/path.name,obj)
    def read(path):
        result=original.campaign.files.read(path)
        if task[0]==5691 and path.name=='CASE_5691.json':
            result=dict(result,before=original.campaign.files.read(h/'RETAIN.json')['before'],action=170)
        return result
    files=SimpleNamespace(read=read,write=store,sha=original.campaign.files.sha)
    return bind(original.run,live=SimpleNamespace(run=call),campaign=SimpleNamespace(files=files))(task)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('cases',nargs='+');parser.add_argument('--workers',type=int,default=1);args=parser.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:
        for result in pool.map(run,[(int(x.split('_')[0]),'_' in x) for x in args.cases]): print(result,flush=True)
