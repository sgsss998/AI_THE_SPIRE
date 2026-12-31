from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_hand_bottle_rules.advanced import edition as template
from ..registered_inventory_controls import edition as parent
from ...oracles.step_checks import mismatch
from . import session
HERE,TAG,Public=session.HERE,session.TAG,session.Public
FILES=('edition.py','session.py','effects.cpp','liquid.py','geometry.py','gym_env.py','../registered_hand_bottle_rules/deferred/edition.py',
       '../../bonfire_colorless/mixed_hand/secret_belt.py','../../combat_edges/last_stops/choices/session.py',
       '../../draw_attack/session.py','../../combat_edges/campaign_stops/skills/session.py','../registered_dagger_roster/integration.py')
clean=bind(template.clean,TAG=TAG,HEALS=frozenset())
def frame(f,base):return base.checks.audit_frame(clean(f))
def transition(b,a,n,base):
    issues=list(base.checks.audit_transition(clean(b),a,clean(n)))
    if b.page not in (session.hand.HAND_PAGE,*session.secret.GRIDS) or not (70<=a<100 or 105<=a<110):return issues
    slot=a-105 if a>=105 else (a-75)%5 if a>=75 else a-70;v=b.state.vector;w=n.state.vector;wire=int(v[17+slot])
    name=session.POT.get(wire)
    if name not in session.FIXED:return issues
    target=(a-75)//5 if 75<=a<100 and name!='EXPLOSIVE_POTION' else -1
    expect=[] if a>=105 else [wire*6+max(0,target+1)]+([wire*6+1] if name=='FLEX_POTION' else [])
    changed=[y for x,y in zip(v[session.START:session.START+50],w[session.START:session.START+50]) if x!=y]
    if (b.page!=n.page or v[:16]!=w[:16] or w[17+slot] or v[26:29]!=w[26:29] or v[322:706]!=w[322:706]
            or v[898:1760]!=w[898:1760] or changed!=expect):
        issues.append(mismatch('potion_at_original_card_picker',dict(slot=slot,expected=expect,selection='unchanged'),dict(page=n.page,pending=changed)))
    return issues
wrap=bind(template.wrap,TAG=TAG,HERE=HERE,FILES=FILES,Public=Public,check_frame=frame,check_transition=transition)
runtime=wrap(parent)
parent_edition=runtime.parent_edition
make_engine=runtime.make_engine
make_session=runtime.make_session
interface_signature=runtime.interface_signature
checks=runtime.checks
