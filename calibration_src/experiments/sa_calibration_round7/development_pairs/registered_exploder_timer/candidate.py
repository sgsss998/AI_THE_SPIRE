"""Expose the retail Explosive countdown for each living Exploder, in physical target order."""
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from silent_env.observation import schema
from ...bonfire_offerings import Session
from ...death_family.thief_rewards.observation.build import build

HERE=Path(__file__).resolve().parent
MONSTER=schema()['enums']['MonsterId']['EXPLODER']+1
BASES=tuple(range(993,1253,52))
TAG='+original-exploder-timers-v1'
START=3652

@lru_cache
def reader():
    with TemporaryDirectory() as temp:return build(temp,HERE/'moves.cpp','_r7_shape_timer')

def lives(f,i):
    v=f.state.vector
    return not f.done and bool(v[7]) and v[i]==MONSTER and v[i+1]>0 and not v[i+4] and not v[i+5]

def values(e,f):
    active=[k for k,i in enumerate(BASES) if lives(f,i)]
    result=[0]*5
    if active:
        rows=reader().read(e._source._env,f.engine_steps)
        for k in active:
            start=BASES[k];wire=rows[k]
            if wire[:3]!=list(f.state.vector[start:start+3]) or wire[-1] not in (1,2,3):
                raise ValueError('Exploder identity or timer differs from current target')
            result[k]=wire[-1]
    return tuple(result)

def trim(f):
    if len(f.state.vector)!=START+5 or not f.state.state_version.endswith(TAG):
        raise ValueError('Expected the registered Exploder state')
    return replace(f,state=replace(f.state,vector=f.state.vector[:START],state_version=f.state.state_version.removesuffix(TAG)))

def wrap(parent):
    original=parent.interface_signature()
    if (original.observation_dimension,original.actions)!=(START,224):raise ValueError('Incompatible parent interface')
    class Public(Session):
        def project(self,f):
            self.parent_frame=f
            return replace(f,state=replace(f.state,vector=f.state.vector+values(self.engine,f),state_version=f.state.state_version+TAG))
    def make_session(engine=None):
        e=parent.make_engine() if engine is None else engine
        return Public(parent.make_session(e),e)
    @lru_cache
    def signature():
        files=[sha256((HERE/name).read_bytes()).hexdigest() for name in ('candidate.py','schema.json','moves.cpp')]
        def derive(old):return sha256(('|'.join([old,TAG,*files])).encode()).hexdigest()
        return replace(original,state_version=original.state_version+TAG,observation_dimension=START+5,
            state_sha256=derive(original.state_sha256),state_decoder_sha256=derive(original.state_decoder_sha256))
    def audit(f):
        prev=trim(f);issues=list(parent.checks.audit_frame(prev))
        for k,i in enumerate(BASES):
            allowed=(1,2,3) if lives(prev,i) else (0,)
            if f.state.vector[START+k] not in allowed:
                issues.append(dict(kind='exploder_timer',slot=k,observed=f.state.vector[START+k],expected=allowed))
        return issues
    def transition(b,a,f):return parent.checks.audit_transition(trim(b),a,trim(f))
    return SimpleNamespace(make_engine=parent.make_engine,make_session=make_session,interface_signature=signature,
        checks=SimpleNamespace(audit_frame=audit,audit_transition=transition),__file__=__file__,__name__=parent.__name__+'.exploder_timer')
