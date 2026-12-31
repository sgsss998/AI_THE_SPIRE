from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from types import SimpleNamespace
from ..registered_dagger_roster import integration
from ...oracles.step_checks import mismatch
from . import source,session
FILES=('edition.py','session.py','spores.py','receipts.py','queue.cpp','../../nested_offers/session.py','../../selection_inventory/card_potions/session.py','../../combat_edges/residual/session.py','../registered_dagger_roster/integration.py')
def wrap(base):
    old=base.interface_signature()
    @lru_cache
    def sig():
        h=sha256()
        for name in FILES:h.update(name.encode());h.update(sha256((source.HERE/name).read_bytes()).digest())
        pin=lambda x:sha256(x.encode()+h.digest()).hexdigest()
        return replace(old,state_version=old.state_version+session.TAG,state_sha256=pin(old.state_sha256),state_decoder_sha256=pin(old.state_decoder_sha256),action_version=old.action_version+session.TAG,action_coordinates=old.action_coordinates+session.TAG,action_contract_sha256=pin(old.action_contract_sha256),action_source_sha256=pin(old.action_source_sha256),action_adapter_version=old.action_adapter_version+session.TAG)
    def make(e=None):
        if e is None:e=base.make_engine()
        return session.Public(base.make_session(e),e)
    def check(f):
        parent=f.offer_parent;issues=list(base.checks.audit_frame(parent));v=list(parent.state.vector);rights=tuple(b or i in f.buttons for i,b in enumerate(parent.supported_actions))
        if f.spore_clock:
            if not f.spore_clock.matches(f) or parent.supported_actions[223]:issues.append(mismatch('spore animation','same dead Fungi and free wait',f.page))
            if not f.spore_clock.settled and parent.state.vector[905]==1:rights=tuple(x or j==223 for j,x in enumerate(rights))
            at=f.spore_clock.offset()+10;expected_powers=(0,)*42 if f.spore_clock.settled else f.spore_clock.powers
            if f.state.vector[at:at+42]!=expected_powers:issues.append(mismatch('spore clock retained powers',expected_powers,f.state.vector[at:at+42]))
        slots=[j for j,w in enumerate(parent.state.vector[17:19]) if w]
        expected=()
        if f.offer_phase=='open':
            if len(slots)==1 and parent.action_gaps==(session.GAP,):
                j=slots[0];kind=session.old.POT.get(parent.state.vector[17+j])
                if kind in {'COLORLESS_POTION','GAMBLERS_BREW','FAIRY_POTION'}:
                    expected=(105+j,) if kind=='FAIRY_POTION' else (70+j,105+j)
            if not expected:issues.append(mismatch('original_second_bottle','one verified occupied slot',slots))
        if f.buttons!=expected or f.offer_phase not in ('','open','queued','discarded','second'):
            issues.append(mismatch('battle_offer_belt_operations',expected,f.buttons))
        if f.offer_phase:
            if f.policy_mask!=f.supported_actions or f.action_gaps:issues.append(mismatch('battle_offer_mask','complete known menu',f.action_gaps))
        elif f.policy_mask!=(rights if f.spore_clock else parent.policy_mask) or f.action_gaps!=parent.action_gaps:issues.append(mismatch('inherited_battle_offer_gate',parent.action_gaps,f.action_gaps))
        for j,w in f.changed_fields:
            if not (session.START<=j<session.START+50 or 993<=j<1253 and parent.state.vector[993+((j-993)//52)*52+4]):issues.append(mismatch('offer_effect_or_corpse','visible queue or retired row',(j,w)))
            v[j]=w
        if tuple(v)!=f.state.vector or rights!=f.supported_actions:issues.append(mismatch('combat_offer_inventory','same parent and checked belt',f.page))
        return issues
    def transition(b,a,n):
        if a==223 and b.spore_clock and not b.spore_clock.settled:
            return [] if session.spores.delta(b,n) else [mismatch('wait for original Fungi death animation','only that actor lost its powers',a)]
        issues=list(base.checks.audit_transition(b.offer_parent,110 if a in b.buttons else a,n.offer_parent))
        if a not in b.buttons:return issues
        slot=a-70 if a<75 else a-105;v=b.state.vector;w=n.state.vector;deferred=[z for j,z in n.changed_fields if session.START<=j<session.START+50]
        if (b.page!=n.page or n.engine_steps!=b.engine_steps+1 or w[17+slot] or v[322:346]!=w[322:346] or v[898:1253]!=w[898:1253] or deferred!=([v[17+slot]*6] if a<75 else [])):
            issues.append(mismatch('second_bottle_during_offer','same cards and one registered effect',(a,deferred)))
        return issues
    return SimpleNamespace(__name__=base.__name__+'.battle_offer',__file__=__file__,parent_edition=base,make_session=make,make_engine=base.make_engine,interface_signature=sig,checks=SimpleNamespace(audit_frame=check,audit_transition=transition))
runtime=wrap(source.parent);parent_edition=source.parent
make_engine,make_session=runtime.make_engine,runtime.make_session
interface_signature,checks=runtime.interface_signature,runtime.checks
geometry=integration.geometry_for(runtime,source.parent.geometry)
SilentA20=integration.gym_for(runtime,source.parent.SilentA20)
