"""Replace the ordinary-louse layer with the same rules plus the two measured slime transitions."""
from types import SimpleNamespace
from pathlib import Path
from ..registered_louse_strike_clock import edition as louse
from ..registered_round23_corpse_clock import controls as previous,receipts as reference
from . import medium,poison
HERE=Path(__file__).resolve().parent
TAG='+struck-slime-sibling-and-poisoned-small-turn-v1'
t=louse.t
rules=SimpleNamespace(**dict(vars(louse.rules),source=medium.source,opened=medium.opened,after_fast_card=medium.following))
clock=louse.earlier.with_rules(rules,TAG,(Path(louse.__file__),Path(__file__),Path(medium.__file__),Path(poison.__file__)))

def wrap(parent):
    inner=clock(parent)
    def session(e=None):
        e=inner.make_engine() if e is None else e
        return poison.Small(inner.make_session(e),e)
    def frame(f):
        p=f.slime_source;issues=list(inner.checks.audit_frame(p))
        if f.state.vector!=poison.view(p,f.expired_fields) or f.supported_actions!=p.supported_actions or f.policy_mask!=p.policy_mask:
            issues.append(louse.earlier.mismatch('small slime on the next turn','same effective field and rights',f.page))
        return issues
    def transition(b,a,n):
        return inner.checks.audit_transition(b.slime_source,a,n.slime_source)
    return SimpleNamespace(**dict(vars(inner),make_session=session,checks=SimpleNamespace(audit_frame=frame,audit_transition=transition)))

def controls(parent):
    names=dict(previous.NAMES)
    by_type=dict(zip(t.LOUSE,('FuzzyLouseDefensive','FuzzyLouseNormal'),strict=True))
    for pair in louse.product(t.LOUSE,repeat=2):names[pair]=tuple(by_type[m] for m in pair)
    names[medium.GROUP]=('SpikeSlime_M','SpikeSlime_L','SpikeSlime_M')
    return louse.bind(previous.controls,remember=louse.bind(previous.remember,timers=rules),event=louse.bind(previous.event,NAMES=names))(parent)
def receipt_parent(parent):
    def allowed(monster,slot,field):
        return (monster in louse.LOUSES and slot in (0,1) and field in (t.POISON,t.WEAK)) or (monster==medium.M and slot==0 and field==t.WEAK) or reference.allowed(monster,slot,field)
    return louse.bind(reference.with_parent,allowed=allowed)(parent)
runtime,geometry,SilentA20=louse.compose(louse.earlier.base,(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
