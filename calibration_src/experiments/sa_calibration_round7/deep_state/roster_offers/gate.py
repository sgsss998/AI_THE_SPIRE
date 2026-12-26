from argparse import ArgumentParser,REMAINDER
from pathlib import Path
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ...native_evidence import gate as witnessed
from ...seven_runner import gate as base
from ..reptomancer_runner import geometry
from ..reptomancer_seven.session import DAGGER,REPTILE
from . import compare

def verify_extra(row,shape):
    receipts=row.get('extended_actions') or []
    if not any(r.get('encounter')=='reptomancer' for r in receipts):return base.verify_extra(row,shape)
    require=base.require
    require(shape.seven and shape.actions==224 and row.get('model_interface')==dict(version=shape.version,actions=shape.actions,observation=shape.width),'Incorrect signed seven-target contract')
    require([(r['index'],r['action']) for r in receipts]==[(i,a) for i,a in enumerate(row['actions']) if a>=193],'Missing or duplicated extended action')
    for r in receipts:
        if r.get('encounter')!='reptomancer':
            base.verify_extra(dict(model_interface=row['model_interface'],actions=[r['action']],extended_actions=[dict(r,index=0)]),shape)
            continue
        addr=base.coordinates.decode(r['action']);actors=r.get('original_bodies',[])
        require(addr is not None and 5<=addr.target<len(actors)<=7 and (r['operation'],r['target'],r['item'])==(addr.kind,addr.target,addr.item),'Invalid original snake target coordinate')
        require(base.SHA.fullmatch(r['source']) and base.SHA.fullmatch(r['after']) and r['source']!=r['after'],'No actual state change')
        require(all(len(z)==7 and z[0] in (DAGGER,REPTILE) and z[2]>0 and 0<=z[1]<=z[2] and z[3]>=0 and not z[5]
                    and (z[4],z[6])==(z[1]==0,z[1]>0) for z in actors),'Invalid recorded monster body')
        require(sum(z[0]==REPTILE for z in actors)==1 and sum(z[6] for z in actors)<=5,'Incorrect dagger roster or number of live enemies')
        require(r['actor']==actors[addr.target] and bool(r['actor'][6]),'Target receipt is gone or disagrees with original list')

verify_episode=bind(base.verify_episode,verify_extra=verify_extra)
validate_original=bind(witnessed.validate_original,compare=compare)
_signed_training=bind(base.training,geometry=geometry,verify_episode=verify_episode)
def training(root,suite,dossier,development,freeze,manifest,release_repo,stats):
    return _signed_training(root,suite,dossier,development,freeze,manifest,release_repo,stats,native_check=validate_original)
evaluate=bind(base.old.evaluate,training=training)
if __name__=='__main__':
    parser=ArgumentParser();parser.add_argument('mode',choices=('prefreeze','train'))
    parser.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[4])
    for name in ('suite','dossier','freeze','manifest','release-repo','output'):
        parser.add_argument('--'+name,type=Path,required=name in ('suite','dossier'))
    parser.add_argument('--exec-training',nargs=REMAINDER);a=parser.parse_args()
    record=evaluate(a.project,a.suite,a.dossier,a.mode,a.freeze,a.manifest,a.release_repo)
    output=json.dumps(record,ensure_ascii=False,indent=2)+'\n'
    if a.output:a.output.write_text(output)
    print(output,end='');raise SystemExit(base.old.dispatch(record,a.exec_training,a.project))
