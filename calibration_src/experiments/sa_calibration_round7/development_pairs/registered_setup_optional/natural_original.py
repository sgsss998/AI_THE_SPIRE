"""Attempt the registered Liquid Memories run from the ordinary original Neow screen, retaining the first divergence."""
import gzip,json
from pathlib import Path
from tempfile import TemporaryDirectory
from . import source,edition
from ..natural_act_four import normal_client,original_prefix
from ...background_native.verify_fresh_offline import config
from experiments.sa_calibration_round3.fresh.replay import model

def run(tag,cap=18):
    job,receipt,prefix=source.case(1504);e,s,f=source.replay(edition,job,[])
    route=json.loads(gzip.decompress((source.HERE/'ROUTE_1504.json.gz').read_bytes()))['actions']
    plan=[]
    for a in route[:cap]:
        d=model(f,e);d.update(action=a,source_page=f.page);plan.append(d);f=source.step(s,f,a)
    d=model(f,e);d['source_page']=f.page;plan.append(d)
    archive=source.HERE/f'NEOW_1504_{tag}.jsonl'
    if archive.exists():raise FileExistsError(archive)
    def prepare(root,display):
        (root/'plan').write_text(json.dumps(dict(seed=job['seed'],display=display,plan=plan,journal=str(archive),transport=config()['snapshot'])));return []
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'peer.py';t=(original_prefix.arena.HERE/'original_peer.py').read_text()
        t=t.replace("if ui=='HAND_SELECT' and 110<=a<120:","if d['source_page']=='LIQUID_MEMORIES_DISCARD' and ui=='GRID' and 110<=a<170:cmd='choose '+str(a-110)\n            if ui=='HAND_SELECT' and 110<=a<120:")
        t=t.replace("diff={k:dict(model=d.get(k),original=v) for k,v in actual.items() if d.get(k)!=v}", """diff={k:dict(model=d.get(k),original=v) for k,v in actual.items() if d.get(k)!=v}
            if d['source_page']=='LIQUID_MEMORIES_DISCARD' and ui=='GRID' and diff.get('page')=={'model':9,'original':4}:
                record_transition={'native_menu':'discard grid','model_page':'LIQUID_MEMORIES_DISCARD','step':index}
                forms.append(record_transition);del diff['page']""")
        if tag!='base':
            t=t.replace("            if rawfile:rawfile.write", """            if (index and plan[index-1].get('action') in range(70,75) and
                    plan[index-1]['potions'][plan[index-1]['action']-70]=='smokebomb' and d['page']==2 and ui=='NONE'):
                if rawfile:rawfile.write(json.dumps(dict(step=index,source=r,while_smoke_resolves=True),separators=(',',':'))+'\\n');rawfile.flush()
                forms.append(dict(step=index,source='used Smoke Bomb',screen=ui,commands=r['available_commands']))
                continue
            if rawfile:rawfile.write""")
        path.write_text(t)
        out=normal_client.run(job['seed'],'natural-1504-'+tag,[],path,prepare)
    out.update(source_case=source.campaign.sha(source.HERE/'CASE_1504.json'),signature=edition.interface_signature().state_sha256)
    source.campaign.write(source.HERE/f'NEOW_1504_{tag}.json',out)
    print(tag,out['inputs'],out['finish'],out['first_difference'],flush=True)
if __name__=='__main__':
    import sys
    run(sys.argv[1],int(sys.argv[2]))
