"""Fourth-act sidecar, using the two installed-game rules with the existing environment ABI."""
from functools import lru_cache
from hashlib import sha256
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
import json,subprocess
from experiments.policy_backend_hand_order.candidate import PINNED_BUILD,PINNED_SHA,ROOT

HERE=Path(__file__).resolve().parent
VENDOR=ROOT/'vendor/sts_lightspeed/src/combat'
EDITS={'BattleContext.cpp':('std::swap(order[i-1], order[collectionsRng.nextInt(i)]);',
    'std::swap(order[i-1], order[retailEthereal.nextInt(i)]);'),
    'MonsterSpecific.cpp':('bc.monsters.arr[1].addBlock(30);',
    'if (!bc.monsters.arr[1].isDeadOrEscaped()) bc.monsters.arr[1].addBlock(30);')}
def normalize(name):
    code=(VENDOR/name).read_text()
    old,new=EDITS[name]
    assert code.count(old)==1
    if name=='BattleContext.cpp':
        marker='int order[CardManager::MAX_HAND_SIZE];'
        assert code.count(marker)==1
        code=code.replace(marker,'java::Random retailEthereal(seed+55ULL*floorNum+getMonsterTurnNumber());\n    '+marker)
    return code.replace(old,new)

@lru_cache
def library():
    if sha256(PINNED_BUILD.read_bytes()).hexdigest()!=PINNED_SHA:raise ValueError('Unrecognized kernel')
    receipt=json.loads(PINNED_BUILD.read_bytes());info=receipt['modules']['_fixture_setup'];directory=PINNED_BUILD.parent
    args=info['args'].copy();index=args.index(str(directory/'sources/_fixture_setup.cpp'))
    with TemporaryDirectory() as tmp:
        files=[]
        for name in EDITS:
            dst=Path(tmp)/name;dst.write_text(normalize(name));files.append(str(dst))
        args[index:index+1]=[str(HERE/'profile.cpp'),*files]
        mod='_r7_fourth_retail_battle';args[-1]=str(Path(tmp)/info['file'].replace('_fixture_setup',mod))
        r=subprocess.run(args,capture_output=True,text=True)
        if r.returncode:raise RuntimeError(r.stderr)
        spec=spec_from_file_location(mod,args[-1]);module=module_from_spec(spec);spec.loader.exec_module(module)
        return module

def install(engine):
    source=engine._source
    if source._env is not None:raise ValueError('Install before reset')
    backend=source._backend;setup=source._setup
    class OriginalEnv(backend.Env):
        def step(self,aid):
            # Branch selection is computed by the engine solely from the in-game roster.
            if library().relevant(self):return library().step(self,aid)
            return super().step(aid)
        def clone(self):
            copied=OriginalEnv();library().copy(copied,self);return copied
    class Module:
        Env=OriginalEnv
        def __getattr__(self,key):return getattr(backend,key)
    class Fixture:
        def make_env(self,*args):
            core=OriginalEnv();library().copy(core,setup.make_env(*args));return core
        def __getattr__(self,key):return getattr(setup,key)
    source._backend=Module();source._setup=Fixture()
    return engine
