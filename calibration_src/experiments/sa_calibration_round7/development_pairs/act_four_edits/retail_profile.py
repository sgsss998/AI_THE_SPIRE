"""Compose the installed-client fourth-act kernel and elite control fix with any compatible edition."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from types import SimpleNamespace
from . import session,profile
from ..three_key_endgame import dream_edition
from ...bonfire_offerings import Session as Projection
from ...opening_inventory import version
TAG='+installed-fourth-battle-v1'

def wrap(parent):
    family=session.wrap(parent)
    def make_engine(**kwargs):
        return profile.install(family.make_engine(**kwargs))
    class Public(Projection):
        def project(self,f):return replace(f,state=replace(f.state,state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        engine=make_engine() if engine is None else engine
        return Public(family.make_session(engine),engine)
    @lru_cache
    def signature():
        root='development_pairs/act_four_edits/'
        sig=version(family.interface_signature(),make_session,TAG,tuple(root+k for k in ('profile.cpp','profile.py','retail_profile.py')))
        native_sources=sha256()
        for k in sorted(profile.EDITS):native_sources.update(profile.normalize(k).encode())
        def bind(v):return sha256((v+native_sources.hexdigest()).encode()).hexdigest()
        return replace(sig,state_sha256=bind(sig.state_sha256),state_decoder_sha256=bind(sig.state_decoder_sha256))
    return SimpleNamespace(make_engine=make_engine,make_session=make_session,interface_signature=signature,checks=family.checks,__name__=parent.__name__+'.installed_fourth')
edition=wrap(dream_edition)
make_engine,make_session=edition.make_engine,edition.make_session
interface_signature,checks=edition.interface_signature,edition.checks
