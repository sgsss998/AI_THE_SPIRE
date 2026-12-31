"""Keep the full policy encoder on a versioned fourth-act native runtime."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import profile,session
from ...three_key_endgame import dream_edition
from ....opening_inventory import version
from ....bonfire_offerings import Session as Projected
from . import build
TAG='+native-fourth-combat-batch-v1'
def wrap(parent=dream_edition,folder=None):
    if folder is not None:
        from pathlib import Path
        import json
        receipt=json.loads((Path(folder)/'BUILD.json').read_bytes())
        if receipt['profile']!='installed_fourth':raise ValueError('The compact candidate requires the installed-client rules')
        native_id=receipt['signature']
    else:native_id=build.signature(True)
    family=session.wrap(parent)
    @lru_cache
    def library():return build.open_build(folder) if folder is not None else build.load()
    install=_local_dependencies(profile.install,library=library)
    def make_engine(**kwargs):return install(family.make_engine(**kwargs))
    class Public(Projected):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        engine=make_engine() if engine is None else engine
        return Public(family.make_session(engine),engine)
    @lru_cache
    def signature():
        p='development_pairs/act_four_edits/training_check/'
        sig=version(family.interface_signature(),make_session,TAG,tuple(p+k for k in ('build.py','binding.cpp.inc','compact.py','elite_death.inc','fatal_before.inc','fatal_after.inc')))
        def bind(previous):return sha256((previous+native_id).encode()).hexdigest()
        return replace(sig,state_sha256=bind(sig.state_sha256),state_decoder_sha256=bind(sig.state_decoder_sha256))
    return SimpleNamespace(make_engine=make_engine,make_session=make_session,interface_signature=signature,checks=family.checks,__name__=parent.__name__+'.native_fourth')
