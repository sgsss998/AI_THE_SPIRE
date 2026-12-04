from dataclasses import replace
from types import SimpleNamespace
from functools import lru_cache
from .. import belt
from ...special_loot.smoke import SMOKE
from . import session
def issue(name,want,got):return dict(kind=name,expected=want,actual=got)

def strip(f,width):
    v=f.state.vector[:-1];mask=list(f.supported_actions[:width]);gaps=f.action_gaps
    inserted=False
    if f.page in ('DELEGATED','SETUP_HAND') and v[905]==2 and v[7] and not f.state.vector[-1]:
        for j,w in enumerate(v[17:22]):
            if w==SMOKE and mask[70+j] and mask[105+j]:
                mask[70+j]=False;inserted=True
    if inserted and belt.GAP not in gaps:gaps=(*gaps,belt.GAP)
    m=tuple(mask)
    return replace(f,state=replace(f.state,vector=v,state_version=f.state.state_version.removesuffix(session.TAG)),
        supported_actions=m,policy_mask=m if f.policy_mask is not None and not inserted else None,
        action_gaps=gaps,action_version=f.action_version.removesuffix(session.TAG))

def for_parent(checks,previous_signature):
    @lru_cache(maxsize=1)
    def dimensions():
        sig=previous_signature()
        return sig.actions,sig.observation_dimension+1
    def frame(f):
        width,length=dimensions()
        v=f.state.vector;a=f.supported_actions
        if len(v)!=length or len(a)!=224:return [issue('smoke_clock_dimensions',(length,224),(len(v),len(a)))]
        problems=[]
        if type(v[-1]) is not int or not 0<=v[-1]<=session.INITIAL_TICKS or bool(a[223])!=bool(v[-1] and session.UNBOUND_WAIT not in f.action_gaps) or v[-1] and (not v[7] or f.done):
            problems.append(issue('invalid_physical_escape_clock','wait on iff 1..151 and still fighting',(a[223],v[-1],bool(v[7]))))
        if v[-1]==1 and any(a[:223]):problems.append(issue("escape_last_tick","only waiting finishes before a new input",a[:223]))
        if width==193 and any(a[193:223]):problems.append(issue('unexpected_reserved_seven_actions','none',a[193:223]))
        if f.policy_mask is not None and a!=f.policy_mask:problems.append(issue('escape_mask','matches complete menu',f.policy_mask))
        if checks:problems+=checks.audit_frame(strip(f,width))
        return problems
    def transition(b,a,n):
        width,_=dimensions()
        if type(a) is not int or not 0<=a<224 or not b.supported_actions[a]:return [issue('invalid_escape_action','supported input',a)]
        t,u=b.state.vector[-1],n.state.vector[-1]
        if a==223:
            if not t or u or n.state.vector[7] or n.done or n.page!='COMBAT_REWARD' or not n.supported_actions[171] or n.state.vector[3]!=b.state.vector[3]:
                return [issue('escape_wait_should_open_empty_reward','same floor, live player, empty reward with Proceed',(n.page,u,n.state.vector[3]))]
            if any(n.state.vector[322:706]):return [issue('escape_reward_offers_items','empty reward list',n.state.vector[322:328])]
            return []
        if 70<=a<75 and b.state.vector[905]==2 and b.state.vector[17+a-70]==SMOKE and not t:
            problems=[]
            if u!=session.INITIAL_TICKS or n.state.vector[17+a-70] or not n.state.vector[7] or n.state.vector[3]!=b.state.vector[3]:
                problems.append(issue('start_escape_clock',(session.INITIAL_TICKS,0,True),(u,n.state.vector[17+a-70],bool(n.state.vector[7]))))
            if b.state.vector[898:1253]!=n.state.vector[898:1253]:
                problems.append(issue('smoke_changed_combat_on_use','player and enemy fields stable',n.state.vector[898:908]))
            return problems
        problems=[]
        if (t and n.state.vector[7] and not n.done and not 0<u<t) or (not t and u):
            problems.append(issue('escape_timer_monotonic','one or more original updates', [t,u]))
        if checks:problems+=checks.audit_transition(strip(b,width),a,strip(n,width))
        return problems
    return SimpleNamespace(audit_frame=frame,audit_transition=transition)
