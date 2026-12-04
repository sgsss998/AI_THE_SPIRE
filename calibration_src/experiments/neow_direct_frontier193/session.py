"""Post-decision S3118 projection for specific Neow direct results on an owned A193 session."""
from string import hexdigits
from experiments.action193_grid import CompactPolicySession as A193
from experiments.policy_neow_cards.session import page,require
from silent_env.action193 import POLICY_VERSION
from silent_env.observation import schema

RELICS=schema()["enums"]["RelicId"]
WIRE={name:index+1 for name,index in RELICS.items()}
ENERGY_RELICS=frozenset(WIRE[n] for n in ("COFFEE_DRIPPER","FUSION_HAMMER","CURSED_KEY","PHILOSOPHERS_STONE"))
RING=WIRE["RING_OF_THE_SNAKE"]
LAMENT=WIRE["NEOWS_LAMENT"]


def project(session,prior,aid,after):
    # Inspect the actual transaction only after the selection went through A193.
    if (prior is None or prior.page!="NEOW_OFFERS" or after.page!="NEOW_RESULT_UNVERIFIED"
            or aid not in (111,113)):
        return after
    old=prior.state.vector
    amount=old[322+6*(aid-110):328+6*(aid-110)]
    inner=session._legacy
    source=inner._source
    v=source.state.vector
    swap=(aid==113 and amount==(9,19,7,0,0,1) and v[32] in ENERGY_RELICS)
    lament=(aid==111 and amount==(9,10,2,3,1,1))
    if not (swap or lament):
        return after
    raw=session._raw
    packet_hash=raw.packet_sha256
    require(type(packet_hash) is str and len(packet_hash)==64 and all(c in hexdigits for c in packet_hash)
            and raw.choice_metadata.get("packet_sha256")==packet_hash
            and raw.state.vector[:112]==v[:112] and raw.state.vector[706:898]==v[706:898]
            and session._current is after and inner._current is session._bound
            and source is session._inner._current and source.page=="DELEGATED" and not source.done
            and session._source._current is session._raw and source.engine_steps==session._source._env.steps
            and prior.action_version==after.action_version==POLICY_VERSION
            and after.engine_steps==source.engine_steps==prior.engine_steps+1
            and old[:10]==(59,66,99,0,1,20,1,0,10,6) and old[22:24]==(13,1)
            and old[32:112]==(RING,0)+(0,)*78
            and v[:6]==old[:6] and v[6:10]==(5,0,10,0) and v[10:23]==old[10:23]
            and v[24:32]==old[24:32] and v[112:322]==old[112:322]
            and v[706:1762]==old[706:1762] and v[1763:1769]==old[1763:1769]
            and v[1770:2683]==old[1770:2683] and v[2748:2968]==old[2748:2968] and v[3114:]==old[3114:],
            "Outside the audited, same-frame Neow post-swap/relic result")
    expected=(v[32],0)+(0,)*78 if swap else (RING,0,LAMENT,4)+(0,)*76
    count=1 if swap else 2
    require(v[32:112]==expected and v[23]==v[1762]==count,
            "Unexpected relic, count, or side effect")
    public=list(old)
    public[23]=public[1762]=count
    public[32:112]=expected
    public[322:706]=[8,0,0,0,0,1]+[0]*378
    public[1769]=1
    public[2683:2748]=[2]+[0]*64
    public[2968:3114]=[2,1]+[0]*144
    result=inner._cost_projection(inner._version(page(source,"NEOW_RESULT",public,{110})))
    return session._sync(result,None)


class NeowDirectMixin:
    def step(self,action_id,*,frame_id,action_version):
        with self._lock:
            prior=self._current
            after=super().step(action_id,frame_id=frame_id,action_version=action_version)
            return project(self,prior,action_id,after)


class CompactPolicySession(NeowDirectMixin,A193):
    pass


class _Wrapper:
    """Delegate normal access; decorate one already-owned A193 session without recreating an Env."""
    def __init__(self,session):
        self._owner=session

    def __getattr__(self,name):
        return getattr(self._owner,name)

    def step(self,action_id,*,frame_id,action_version):
        s=self._owner
        with s._lock:
            before=s._current
            after=s.step(action_id,frame_id=frame_id,action_version=action_version)
            return project(s,before,action_id,after)


def wrap(session):
    if isinstance(session,(NeowDirectMixin,_Wrapper)):
        return session
    return _Wrapper(session)
