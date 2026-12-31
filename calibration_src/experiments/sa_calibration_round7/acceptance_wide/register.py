"""Explicit future-only seal and registration. A failed readiness check writes nothing."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..seven_runner import register as original
from ..background_native import adjudicate
from . import gate,runtime

def jobs(count,history,natives,salt):
    declared=bind(original.make_jobs,runner=runtime.process)(count,history,natives,salt)
    return runtime.process.process_jobs(declared,'frozen-process|'+salt)

def frozen_sources(document):
    env=document['environment']
    for group in ('trainer_project_inputs','native_project_inputs'):
        sources=env.get(group)
        if not isinstance(sources,dict) or not sources or any(document['input_hashes'].get(k)!=v or not gate.base.SHA.fullmatch(v) for k,v in sources.items()):
            raise ValueError('Release map omits verified trainer or original game inputs: '+group)

def validate_plan(plan,seal,freeze):
    check=gate.req
    check(set(plan)=={'created','purpose','cap','environment','input_hashes','freeze_sha256','release_commit','jobs'} and plan['purpose']=='acceptance','Unexpected held-out registration fields')
    check(type(plan['cap']) is int and plan['cap']>0 and plan['freeze_sha256']==gate.base.hashfile(freeze)
          and plan['environment']==seal['environment'] and plan['input_hashes']==seal['input_hashes'] and plan['release_commit']==seal['release_commit'],'Wrong freeze or edition')
    rows=plan['jobs'];slots={0,3333,9999}
    check(len(rows)==10000 and len({gate.base.u64(row['seed']) for row in rows})==10000,'Expected 10000 distinct held-out rows')
    frozen_sources(seal)
    suite=gate.base.local(runtime.campaign.HERE.parents[1],seal['suite'])
    check(gate.base.hashfile(suite)==seal['suite_sha256'],'Signed suite content changed')
    native_by_index={entry['index']:entry['folder'] for entry in gate.suite_check(gate.base.read(suite))['native_slots']}
    for i,(row,wanted) in enumerate(zip(rows,runtime.process.assignments(10000,slots),strict=True)):
        check(row['index']==i and row['strategy']==wanted,'Wrong policy or preassigned index')
        extra={'native_trace_sha256','original_folder'} if i in slots else set()
        check(set(row)=={'index','seed','strategy','process_rng'}|extra,'Unexpected job fields')
        if i in slots:
            check(row['original_folder']==native_by_index[i] and gate.base.SHA.fullmatch(row['native_trace_sha256']),'Wrong preregistered original or journal')
    check(runtime.process.process_jobs(rows,'frozen-process|'+seal['freeze_id'])==rows,'Held-out initial random words or pitch differ')

def seal(root,suite,dossier,release,commit,mapping,destination):
    def exclusive(path,document):
        frozen_sources(document)
        original.exclusive(path,document)
    return bind(original.seal,runner=runtime,wide_gate=gate,exclusive=exclusive)(root,suite,dossier,release,commit,mapping,destination)

def register(root,suite,freeze,folder,cap):
    wrapped=SimpleNamespace(**dict(vars(original.gate),parse_suite=gate.suite_check))
    def commit(path,data):
        validate_plan(data,gate.base.read(freeze),freeze)
        original.exclusive(path,data)
    return bind(original.register,gate=wrapped,runner=runtime,wide_gate=gate,make_jobs=jobs,exclusive=commit)(root,suite,freeze,folder,cap)

if __name__=='__main__':
    p=ArgumentParser(description=__doc__);p.add_argument('mode',choices=('seal','register'))
    for key in ('suite','freeze','dossier','release','mapping','folder'):p.add_argument('--'+key,type=Path,required=key in ('suite','freeze'))
    p.add_argument('--commit');p.add_argument('--cap',type=int,default=2000)
    a=p.parse_args();root=runtime.campaign.HERE.parents[1]
    if a.mode=='seal':
        if not all((a.dossier,a.release,a.mapping,a.commit)):p.error('Missing release evidence')
        seal(root,a.suite,a.dossier,a.release,a.commit,a.mapping,a.freeze)
    else:
        if not a.folder:p.error('Expected a distinct acceptance directory')
        register(root,a.suite,a.freeze,a.folder,a.cap)
