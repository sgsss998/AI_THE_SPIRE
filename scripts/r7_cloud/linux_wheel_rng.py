"""Register the historic hidden-RNG reader on the same native Linux hand-order core."""
from functools import lru_cache
import hashlib
import importlib
import json
from pathlib import Path
import sys

from linux_frontier import REF, compile_observer, write
from linux_hand_runtime import HAND, checked
from linux_receipt import digest

DIR=Path('experiments/common_relic193/hidden')
MANIFEST=DIR/'build/88598af4-b025-440b-84df-ed0eaba1082c/BUILD.json'
PIN='a45f86bb5376860457c8a61512af5f343d37c27f77c09c8ba990e6adbd76538d'
SOURCES={'probe.cpp':'ccb019fdbc632ce1eb0dfcf731f934d11b1ddf89cb42f960ae8d0993fc85299c',
         'build.py':'b570177211ddb6556c0b455c91f548dc71141eba359e445082d576f0a49caf2c',
         'verify.py':'9114a5a35e44b58be064110e2af7f384bbb0879650befdd2cd587e67a60b1604'}
NAME='_hidden_neow_common_test'
SEEDS={1:'62624d9eb8a3ec1203f058898af0839daefbe3ffc5845f8beb86099902fd82b7',
       35:'295d5f0c23f48788db3b3798ca252dfc138e374c8712a2418b1db5ecbc43919f'}

def install(runtime,profile,registry,evidence,compiler):
    extension=importlib.import_module('experiments.policy_event_integration.session')
    prior=extension.load_extension
    allowed={(base/MANIFEST).resolve() for base in (runtime,profile)}
    @lru_cache(maxsize=1)
    def build():
        for name,sha in SOURCES.items():
            for base in (REF,runtime,profile):checked(base/DIR/name,sha)
        reference=importlib.import_module('experiments.common_relic193.hidden.verify')
        if reference.PIN!=PIN or reference.BUILD.resolve() not in allowed:
            raise ValueError('Different historical hidden reader family')
        destination=evidence/'hidden-wheel-rng'
        destination.mkdir()
        module,receipt=compile_observer(runtime,destination,NAME,runtime/DIR/'probe.cpp',SOURCES['probe.cpp'],registry,compiler)
        write(destination,'EQUIVALENCE.json',dict(module=NAME,reference_manifest_sha256=PIN,reference_hand_sha256=HAND,
              sources=SOURCES,linux_compile_receipt_sha256=digest(receipt),linux_hand_sha256=digest(registry)))
        return module
    def select(manifest,wanted):
        path=Path(manifest).resolve()
        if path not in allowed and wanted!=PIN:return prior(manifest,wanted)
        if path not in allowed or wanted!=PIN:raise ValueError('Mismatched hidden wheel-RNG source or historical pin')
        if path.exists():checked(path,PIN)
        return build()
    for loaded in tuple(sys.modules.values()):
        if getattr(loaded,'__name__','').startswith('experiments.'):
            for k,fn in tuple(vars(loaded).items()):
                if fn is prior:setattr(loaded,k,select)
    return build

def verify(build,edition,output):
    module=build();summaries={}
    for seed,expected in SEEDS.items():
        engine=edition.make_engine(process_words=(137,683),purchase_sound=True)
        frame=edition.make_session(engine).reset(seed,ascension=20,final_act=True)
        observation=module.audit(engine._source._env)
        value=hashlib.sha256(json.dumps(observation,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        if frame.page!='NEOW_TALK' or len(observation['all_rng'])!=14 or value!=expected:
            raise ValueError(f'Wheel reader disagrees at historical Mac seed {seed}: {value}')
        summaries[seed]=dict(page=frame.page,sha256=value,streams=len(observation['all_rng']),
                             pools={k:len(observation[k]) for k in ('common','uncommon','rare','shop','boss')})
    write(output,'HIDDEN_WHEEL_OPENINGS.json',dict(edition=edition.interface_signature().state_sha256,openings=summaries))
