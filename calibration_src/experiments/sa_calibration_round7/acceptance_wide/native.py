"""Compare a completed, independently recorded blank-seed original against its pre-registered simulation."""
from argparse import ArgumentParser
from pathlib import Path
import time
from ..background_native import adjudicate
from ..seven_runner.register import exclusive
from . import gate,register,runtime

def compare(folder,freeze,manifest):
    folder=folder.resolve();name=adjudicate.validate_freeze(freeze,manifest)
    seal=gate.base.read(freeze);plan=gate.base.read(manifest)
    register.validate_plan(plan,seal,freeze)
    gate.req(runtime.environment(name)==plan['environment'],'Signed comparison environment changed')
    _,_,original=adjudicate.check_original(folder,False)
    root=runtime.campaign.HERE.parents[1]
    matches=[j for j in plan['jobs'] if j['strategy']=='native_transcript' and gate.base.local(root,j['original_folder'])==folder]
    gate.req(len(matches)==1 and matches[0]['native_trace_sha256']==original['journal_sha256'] and
             original['seed']==gate.base.u64(matches[0]['seed']),'Recording does not match its reserved original slot')
    start=gate.base.read(folder/'START_INPUT.json');result=gate.base.read(folder/'RESULT.json')
    gate.req(start['seed_argument'] is None and not start.get('development_archive') and
             start['freeze_sha256']==result['freeze_sha256']==gate.base.hashfile(freeze),'Original is not a new game under the freeze')
    stamp=folder/'FIRST_COMPARISON.json';digest=gate.base.hashfile(folder/'RESULT.json')
    if not stamp.exists():exclusive(stamp,dict(at=time.time(),original_result_sha256=digest))
    gate.req(gate.base.read(stamp)['original_result_sha256']==digest,'Original changed after the first comparison')
    recorded=gate.compare.adjudicate(folder,name);target=folder/'COMPARISON.json'
    if target.exists():gate.req(gate.base.same(gate.base.read(target),recorded),'Existing original comparison differs')
    else:exclusive(target,recorded)
    return {k:recorded[k] for k in ('seed','original_inputs','checked_original_inputs','first_problem','passing_in_measured_scope')}
if __name__=='__main__':
    p=ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('--freeze',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True)
    a=p.parse_args();print(compare(a.folder,a.freeze,a.manifest))
