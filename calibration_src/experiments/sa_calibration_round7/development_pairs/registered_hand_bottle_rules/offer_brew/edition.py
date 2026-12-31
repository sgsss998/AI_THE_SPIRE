from pathlib import Path
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....nested_offers.audit import pure
from ..swift import edition as parent
from ..advanced import edition as toy
from .session import Public,TAG,brew

HERE=Path(__file__).resolve().parent
FILES=('edition.py','session.py','geometry.py','gym_env.py','../deferred/edition.py',
       '../../../nested_offers/session.py','../../../nested_offers/audit.py','../../../ordinary_pairs/brew/session.py',
       '../../../ordinary_pairs/brew/grants.cpp','../../../selection_inventory/belt.cpp','../../registered_dagger_roster/integration.py')
clean=bind(toy.clean,TAG=TAG,HEALS=frozenset())
def frame(f,base):return base.checks.audit_frame(clean(f))
def transition(b,a,n,base):
    issues=list(base.checks.audit_transition(clean(b),a,clean(n)));v=b.state.vector;w=n.state.vector
    if not pure(v) or not (70<=a<75 or 105<=a<110):return issues
    slot=a-(70 if a<75 else 105)
    if v[17+slot]!=brew.effects.BREW:return issues
    changed=[q for p,q in zip(v[brew.START:brew.START+50],w[brew.START:brew.START+50]) if p!=q]
    if (not pure(w) or b.page!=n.page or v[322:346]!=w[322:346] or v[898:1760]!=w[898:1760] or w[17+slot] or
            len(changed)!=(v[16] if a<75 else 0) or any(q-brew.GRANT not in brew.KNOWN_WIRES for q in changed)):
        issues.append(toy.mismatch('brew_on_colorless_offer','same three available cards and one grant per slot',changed))
    return issues
wrap=bind(toy.wrap,TAG=TAG,HERE=HERE,FILES=FILES,Public=Public,check_frame=frame,check_transition=transition)
runtime=wrap(parent)
parent_edition=runtime.parent_edition
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
