"""Independently rerun the 343 edition with its corrected shop verifier and compare Mac evidence."""
import argparse
import gzip
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import sys
import tempfile

import probe_runtime as probe
from linux_fixed704 import CHANGEABLE, checked, digest, document

NAME='registered_combat_and_merchant_gifts'
MODULE=f'{probe.PAIR}.{NAME}'
MAC='343c654fe69da7c201664cd61f74227ae6d32616d12e7cf29f047419258094c6'
RUNNER='73e1ccba3074990ec60807614386ad2d578403c6578961947540f6436960edb4'
MANIFEST='398fdd7b2619bd56eb14e3fb6cb3fb82a1ad54d957ac9a8681ae2c266e272b03'
TABLE_SHA='f8a43a3326d9eec1ea6a503cff7dfd3d86603ed4a840acba9c3f2869bef32439'
REF_SHA='3c85346e912c5ec2e682911dd6f77ea67f7928ec06feb95037080404186cfcbe'
BASE=probe.REPORTS/'development_pairs'/NAME/'cohort'/MAC/RUNNER
TIMING={'worker_maxrss_bytes','worker_seconds'}

def load():
    ref=json.loads(checked(Path(__file__).with_name('new343_reference.json').read_bytes(),REF_SHA,'343 Mac interface'))
    table=json.loads(checked((BASE/'RESULT_0_of_1.json').read_bytes(),TABLE_SHA,'343 Mac audited cohort'))
    if (ref['entry']!=table['entry'] or ref['entry']!=MODULE+'.edition' or ref['contract']['state_sha256']!=MAC
        or table['signature']!=MAC or table['runner']!=ref['runner'] or table['runner']!=RUNNER
        or table['source_manifest']!=MANIFEST or table['count']!=367 or len(table['rows'])!=367):
        raise ValueError('Different 343 registration or cohort')
    for src,expected in table['runner_sources'].items():
        checked((probe.PUBLIC/'experiments/sa_calibration_round7'/src).read_bytes(),expected,src)
    ids=set()
    for item in table['rows']:
        i=item['index']
        if i in ids:raise ValueError('Repeated Mac reference job')
        ids.add(i)
        packed=read_route(item)
        a=packed['row'];job=packed['identity']['job']
        if (job['index']!=i or a['seed']!=item['seed'] or a['strategy']!=item['strategy']
            or len(a['actions'])!=item['decisions'] or a['trace_sha256']!=item['trace']
            or not a['determinism']['matched'] or a['determinism']['repeat_trace_sha256']!=item['trace']
            or packed['identity']['manifest']!=MANIFEST or packed['identity']['signature']!=MAC):
            raise ValueError(f'Inconsistent Mac route {i}')
    return ref,table

def read_route(item):
    raw=checked((BASE/'routes'/f"{item['index']:04}.json.gz").read_bytes(),item['record'],'343 Mac gameplay')
    return json.loads(gzip.decompress(raw))

def register(run,ref,table,out,build):
    from experiments.sa_calibration_round7 import episode
    sig=run.edition.interface_signature().metadata()
    sources=run.sources()
    if sources!=table['runner_sources'] or digest(json.dumps(sources,sort_keys=True).encode())!=RUNNER:
        raise ValueError('Runtime imported a different implementation of the corrected verifier')
    expected=ref['contract']
    if set(expected)!=set(sig) or {k for k in sig if expected[k]!=sig[k]}-CHANGEABLE:
        raise ValueError('343 interface coordinates or logical contract differs')
    if not build and expected!=sig:raise ValueError('Mac executable identity differs from reference')
    for k,registered in ref['openings'].items():
        f=run.edition.make_session().reset(int(k))
        obs=dict(full_fingerprint=episode.fingerprint(f).hex(),page=f.page,
                 state=digest(episode.state_bytes(f.state.vector)),legal=digest(bytes(f.supported_actions)))
        if obs!=registered:raise ValueError(f'Independent 343 complete opening differs at seed {k}')
    document(out/'REGISTRATION.json',dict(platform=platform.system(),runtime=sig,mac=MAC,runner=RUNNER,
             imported=run.edition.__name__,verify=run.verify.__module__,source_manifest=MANIFEST,
             mac_table_sha256=TABLE_SHA,original_openings=ref['openings'],build=str(build) if build else None))
    return sig['state_sha256']

def compare_row(a,b):
    if set(a)!=set(b):return dict(fields=[sorted(set(a)-set(b)),sorted(set(b)-set(a))])
    return {key:dict(mac=a[key],actual=b[key]) for key in sorted(a) if key not in TIMING and a[key]!=b[key]}

def play(run,table,indices,output,signature):
    from experiments.sa_calibration_round7.development_pairs.registered_unified_candidate import batch
    tasks=batch.registered_tasks(signature,output)
    by_index={task[0]['index']:task for task in tasks}
    refs={r['index']:r for r in table['rows']}
    if set(by_index)!=set(refs) or not set(indices)<=set(refs):raise ValueError('Different cohort inputs')
    matches=0;errors=0
    for i in indices:
        task=by_index[i];ref=refs[i];mac=read_route(ref)
        if (task[0]!=mac['identity']['job'] or task[1]!=mac['identity']['original_trace']
            or len(task[2])!=ref['old_decisions']):
            raise ValueError(f'Different source policy or RNG inputs at {i}')
        path=output/'routes'/f'{i:04}.json.gz'
        if path.exists():raise ValueError(f'{i}: existing output cannot count as a fresh run')
        try:
            entry,proof=run.replay(task)
            # The production report writes tuples such as (step, label) as JSON arrays.
            entry,proof=json.loads(json.dumps([entry,proof],allow_nan=False))
            actual=json.loads(gzip.decompress(path.read_bytes()))
            identity=dict(mac['identity'],signature=signature)
            if actual['identity']!=identity:raise ValueError('Fresh route identity changed')
            business={k:v for k,v in entry.items() if k!='record'}
            want={k:v for k,v in ref.items() if k!='record'}
            diff=compare_row(mac['row'],actual['row'])
            for k in set(business)|set(want):
                if business.get(k)!=want.get(k):diff['summary.'+k]=dict(mac=want.get(k),actual=business.get(k))
            expected=table['target_evidence'].get(str(i),[])
            if proof!=expected:diff['independent_action_verifier']=dict(mac=expected,actual=proof)
            document(output/f'comparison/{i:04}.json',dict(index=i,signature=signature,mac_record=ref['record'],
                     runtime_record=entry['record'],matched=not diff,different=diff,proof=proof))
            matches+=not diff
        except Exception as exc:
            import traceback
            errors+=1
            document(output/f'errors/{i:04}.json',dict(index=i,exception=repr(exc),traceback=traceback.format_exc()))
        print(i,'processed',flush=True)
    document(output/'SHARD.json',dict(edition=run.NAME,signature=signature,runner=RUNNER,indices=indices,
                                     matched=matches,errors=errors,differing=len(indices)-matches-errors))
    return matches==len(indices)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preflight',action='store_true')
    parser.add_argument('--runtime',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--linux-hand',type=Path)
    parser.add_argument('--registered-frontier',type=Path)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--indices',type=int,nargs='+',help='original development job indices')
    group.add_argument('--positions',type=int,nargs=2,metavar=('START','STOP'),help='half-open positions in the sorted 367')
    args=parser.parse_args();ref,table=load()
    if args.preflight:
        print('Validated 367 original jobs, 30 runner sources and corrected Mac verifier; 0 games played.')
        return 0
    if not args.runtime or not args.output or not __debug__:parser.error('Require runtime, output and assertions')
    indices=args.indices
    if args.positions:
        start,stop=args.positions
        if not 0<=start<stop<=367:parser.error('Choose a range within the 367 positions')
        indices=sorted(r['index'] for r in table['rows'])[start:stop]
    if not indices or len(set(indices))!=len(indices):parser.error('Supply unique --indices or --positions')
    runtime,output=args.runtime.resolve(),args.output.resolve()
    if (not runtime.is_dir() or probe.inside(runtime,probe.REPO) or probe.inside(probe.REPO,runtime)
        or probe.inside(output,probe.REPO) or probe.inside(output,runtime) or probe.inside(runtime,output)):
        parser.error('Use separate runtime, release checkout and output directories')
    output.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix='343-cohort-',dir=output))
    build=None
    if platform.system()=='Linux':
        if not args.linux_hand:parser.error('Supply the actual Linux --linux-hand receipt')
        build=work/'build';build.mkdir();status={}
        try:probe.run(runtime,build,False,status,args.linux_hand.resolve(),True,args.registered_frontier.resolve() if args.registered_frontier else None)
        finally:document(build/'STATUS.json',status)
    elif platform.system()=='Darwin':
        os.chdir(runtime);sys.dont_write_bytecode=True
        sys.path[:0]=[str(runtime/p) for p in ('.','scripts','src','build','vendor/sts-lightspeed-toolkit')]
    else:parser.error('Only Mac or the registered Linux build is supported')
    run=importlib.import_module(MODULE+'.run')
    sig=register(run,ref,table,work,build)
    print(work,flush=True)
    return int(not play(run,table,indices,work,sig))

if __name__=='__main__':sys.exit(main())
