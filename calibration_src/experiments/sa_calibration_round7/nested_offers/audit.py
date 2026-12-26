"""Verify queue and physical card display without consulting the simulator engine."""
from types import SimpleNamespace
from silent_env.observation import schema
POWER=schema()['enums']['Potion']['POWER_POTION']+1
def issue(k,expect,actual):return dict(kind=k,expected=expect,actual=actual)
def pure(v):
    return len(v)>=3223 and v[5:8]==(20,9,1) and v[26:29]==(3,1,0) and all(v[322+6*i]==1 for i in range(3))
def for_parent(prior):
    def frame(f):return prior.audit_frame(f)
    def transition(b,a,n):
        issues=prior.audit_transition(b,a,n);v,w=b.state.vector,n.state.vector
        if not pure(v) or not (70<=a<75 or 105<=a<110):return issues
        slot=a-(70 if a<75 else 105)
        if v[17+slot]!=POWER:return issues
        observed=[q for p,q in zip(v[3173:3223],w[3173:3223]) if p!=q]
        expected=[6*POWER] if a<75 else []
        if (not pure(w) or b.page!=n.page or v[322:346]!=w[322:346] or v[898:1760]!=w[898:1760] or
            w[17+slot] or observed!=expected):
            issues.append(issue('nested_power_potion_during_card_offer',dict(slot=slot,queue=expected,first_three_cards='unchanged'),dict(slot=w[17+slot],queue=observed)))
        return issues
    return SimpleNamespace(audit_frame=frame,audit_transition=transition)
