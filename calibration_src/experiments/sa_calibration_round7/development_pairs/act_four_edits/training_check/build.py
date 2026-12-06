"""Compile the shipped vector loop and actual search branch primitive against the same isolated kernel."""
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
from tempfile import TemporaryDirectory
import json,os,subprocess
from .. import profile

HERE=Path(__file__).resolve().parent
PREFIX=profile.PINNED_BUILD.parent/'sources'
def once(code,old,new):
    if code.count(old)!=1:raise ValueError('Source version differs from the audited kernel')
    return code.replace(old,new)
def sources(fixed):
    if not fixed:return {}
    b=profile.normalize('BattleContext.cpp')
    b=once(b,'retailEthereal.nextInt(i)','((encounter==MonsterEncounter::SHIELD_AND_SPEAR || encounter==MonsterEncounter::THE_HEART) ? retailEthereal : collectionsRng).nextInt(i)')
    start='void BattleContext::executeActions() {'
    b=once(b,start,start+'\n'+(HERE/'fatal_before.inc').read_text())
    end='\n}\n\nstatic DamageMatrix cardDamageMatrix'
    b=once(b,end,'\n'+(HERE/'fatal_after.inc').read_text()+end)
    m=(profile.VENDOR/'Monster.cpp').read_text()
    begin='    --bc.monsters.monstersAlive;\n    const int specimenPoison'
    m=once(m,begin,'    --bc.monsters.monstersAlive;\n'+(HERE/'elite_death.inc').read_text()+'\n    const int specimenPoison')
    physical='(bc.encounter==MonsterEncounter::SHIELD_AND_SPEAR || bc.encounter==MonsterEncounter::THE_HEART)'
    enumerator=(profile.VENDOR.parent/'sim/search/BattleScumSearcher2.cpp').read_text()
    enumerator=once(enumerator,'if (handIdx > 0) {','if (handIdx > 0 && !'+physical+') {')
    key='            enumerateCardSelectActions(node, bc);'
    full='''            if (FOURTH && bc.cardSelectInfo.pickCount==1 &&
                (bc.cardSelectInfo.cardSelectTask==CardSelectTask::DISCARD || bc.cardSelectInfo.cardSelectTask==CardSelectTask::RETAIN)) {
                for (const auto& option : search::Action::enumerateCardSelectActions(bc))
                    if (option.isValidAction(bc)) node.edges.push_back({option});
            } else {
                enumerateCardSelectActions(node, bc);
            }'''
    enumerator=once(enumerator,key,full.replace('FOURTH',physical))
    return {'BattleContext.cpp':b,'MonsterSpecific.cpp':profile.normalize('MonsterSpecific.cpp'),'Monster.cpp':m,'BattleScumSearcher2.cpp':enumerator}

def rendered(fixed):
    release=profile.PINNED_BUILD
    if sha256(release.read_bytes()).hexdigest()!=profile.PINNED_SHA:raise ValueError('Unsupported frozen ABI')
    code=(PREFIX/'sts_env.cpp').read_text()
    declaration='PYBIND11_MODULE(sts_env, m) {'
    if declaration not in code:raise ValueError('Unsupported vector source')
    prefix=code[:code.index(declaration)]
    mod='_r7_vector_retail_fourth' if fixed else '_r7_vector_historical_fourth'
    return mod,prefix+(HERE/'binding.cpp.inc').read_text().replace('CURRENT_MODULE',mod),sources(fixed)

def omp_paths():
    options=[Path(p) for p in (os.environ.get('LIBOMP_PREFIX',''),'/opt/homebrew/opt/libomp','/usr/local/opt/libomp') if p]
    for prefix in options:
        if (prefix/'include/omp.h').is_file() and (prefix/'lib/libomp.dylib').is_file():return prefix
    raise FileNotFoundError('The optional OpenMP build requires the libomp headers and library')
def signature(fixed,openmp=False):
    mod,binding,upstream=rendered(fixed)
    archive=PREFIX/'libsts_core.a'
    return sha256(json.dumps(dict(module=mod,openmp_library=sha256((omp_paths()/'lib/libomp.dylib').read_bytes()).hexdigest() if openmp else None,binding=sha256(binding.encode()).hexdigest(),
        archive=sha256(archive.read_bytes()).hexdigest(),sources={k:sha256(v.encode()).hexdigest() for k,v in upstream.items()}),sort_keys=True).encode()).hexdigest()
def materialize(dst,fixed=True,openmp=False):
    dst=Path(dst).resolve()
    if dst.exists() and (not dst.is_dir() or any(dst.iterdir())):raise FileExistsError('Choose a new or empty build destination')
    dst.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=dst.parent) as tmp:
        stage=Path(tmp)/'release'
        receipt=_materialize(stage,fixed,openmp)
        os.replace(stage,dst)
        return receipt
def _materialize(dst,fixed,openmp):
    import shutil
    dst=Path(dst);dst.mkdir(parents=True,exist_ok=True)
    name,wrapper,upstream=rendered(fixed)
    info=json.loads(profile.PINNED_BUILD.read_bytes())['modules']['_fixture_setup']
    args=list(info['args']);index=args.index(str(PREFIX/'_fixture_setup.cpp'))
    signature_id=signature(fixed,openmp)
    receipt=dst/'BUILD.json'
    if receipt.exists() or any(dst.iterdir()):raise FileExistsError('Use a fresh output directory')
    archive=dst/'libsts_fourth.a'
    shutil.copyfile(PREFIX/'libsts_core.a',archive)
    def command(argv):
        r=subprocess.run(argv,capture_output=True,text=True)
        if r.returncode:raise RuntimeError(r.stderr)
        return r.stdout
    compile_flags=args[1:index]
    for flag in ('-bundle','-undefined','dynamic_lookup'):compile_flags.remove(flag)
    with TemporaryDirectory() as tmp:
        inputs=[]
        for fname,body in upstream.items():
            path=Path(tmp)/fname;path.write_text(body);obj=path.with_name(fname+'.o')
            command([args[0],*compile_flags,'-c',str(path),'-o',str(obj)]);inputs.append(obj)
        if inputs:
            current=command(['/usr/bin/ar','-t',str(archive)]).splitlines()
            if any(current.count(x.name)!=1 for x in inputs):raise ValueError('Frozen archive members changed')
            command(['/usr/bin/ar','-r',str(archive),*map(str,inputs)])
            command(['/usr/bin/ranlib',str(archive)])
        source=Path(tmp)/'dispatch.cpp';source.write_text(wrapper);args[index]=str(source);args[index+1]=str(archive)
        if openmp:
            lib=omp_paths();args[1:1]=['-Xpreprocessor','-fopenmp','-I'+str(lib/'include'),'-L'+str(lib/'lib'),'-Wl,-rpath,'+str(lib/'lib'),'-lomp']
        args[-1]=str(dst/info['file'].replace('_fixture_setup',name));command(args)
    result=dict(signature=signature_id,openmp=openmp,profile='installed_fourth' if fixed else 'historical',module=name,extension=Path(args[-1]).name,
                static_library=archive.name,archive_sha256=sha256(archive.read_bytes()).hexdigest(),extension_sha256=sha256(Path(args[-1]).read_bytes()).hexdigest(),
                basis_sha256=profile.PINNED_SHA,native_S=1761,native_A=146)
    receipt.write_text(json.dumps(result,indent=2)+'\n');return result

def open_build(folder):
    dst=Path(folder);info=json.loads((dst/'BUILD.json').read_bytes())
    if info['profile'] not in ('installed_fourth','historical'):raise ValueError('Unrecognized profile')
    fixed=info['profile']=='installed_fourth'
    if info['signature']!=signature(fixed,info['openmp']) or info['module']!=rendered(fixed)[0]:raise ValueError('Wrong native release')
    lib=dst/info['extension'];archive=dst/info['static_library']
    if sha256(lib.read_bytes()).hexdigest()!=info['extension_sha256'] or sha256(archive.read_bytes()).hexdigest()!=info['archive_sha256']:raise ValueError('Native artifact changed')
    spec=spec_from_file_location(info['module'],lib);module=module_from_spec(spec);spec.loader.exec_module(module)
    return module
@lru_cache
def load(fixed=True):
    with TemporaryDirectory() as tmp:
        materialize(tmp,fixed);return open_build(tmp)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--profile',choices=('installed-fourth','historical'),default='installed-fourth')
    p.add_argument('--openmp',action='store_true',help='Enable the OpenMP vector loop')
    args=p.parse_args();print(json.dumps(materialize(args.output,args.profile=='installed-fourth',args.openmp),indent=2))
