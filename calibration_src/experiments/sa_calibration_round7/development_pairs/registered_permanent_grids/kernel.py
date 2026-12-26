"""Build the signed native Astrolabe transition including the original ordered curse pool."""
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from ...death_family.thief_rewards.observation.build import build
from experiments.policy_backend_hand_order.candidate import ROOT
HERE=Path(__file__).resolve().parent

def source_text():
    source=(ROOT/'vendor/sts_lightspeed/src/game/Game.cpp').read_text()
    start=source.index('CardId sts::getRandomCurse(Random &rng, CardId exclude) {')
    end=source.index('\n}',start)+2
    old=source[start:end]
    if 'if (curseCardPool[idx] == exclude)' not in old:raise ValueError('Unexpected parent curse picker')
    return source[:start]+'''CardId sts::getRandomCurse(Random &rng, CardId exclude) {
    int pos=0;
    while (pos<curseCardPoolSize && curseCardPool[pos]!=exclude) ++pos;
    const int bound=curseCardPoolSize-(pos<curseCardPoolSize?1:0);
    int index=rng.random(bound-1);
    return curseCardPool[index>=pos ? index+1 : index];
}'''+source[end:]

@lru_cache
def library():
    with TemporaryDirectory() as tmp:
        combined=Path(tmp)/'filtered.cpp'
        combined.write_text(source_text()+'\n'+(HERE/'astro_kernel.cpp').read_text())
        return build(tmp,combined,'_r7_astro_filtered_pool')

def install(engine):
    if getattr(engine,'_astro_filtered_kernel',False):return engine
    raw=engine._source;backend=raw._backend;setup=raw._setup
    if raw._env is not None:raise ValueError('Install the transformation rule before the initial state')
    class Env(backend.Env):
        def step(self,action):
            return library().step(self,action) if library().relevant(self) else super().step(action)
        def clone(self):
            other=Env();library().copy(other,self);return other
    class Backend:
        def __getattr__(self,name):return getattr(backend,name)
    class Fixture:
        def make_env(self,*args):
            other=Env();library().copy(other,setup.make_env(*args));return other
        def __getattr__(self,name):return getattr(setup,name)
    module=Backend();module.Env=Env
    raw._backend=module;raw._setup=Fixture();engine._astro_filtered_kernel=True
    return engine
