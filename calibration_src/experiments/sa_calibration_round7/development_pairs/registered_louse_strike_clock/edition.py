"""Apply the same independently observed Strike and death clocks to ordinary red and green louse pairs."""
from pathlib import Path
from types import SimpleNamespace
from itertools import product
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..registered_round23_corpse_clock import edition as earlier,controls as previous,receipts as old_receipts
from ..registered_rewards_and_guardian.composition import compose
t=earlier.timers
HERE=Path(__file__).resolve().parent
LOUSES=frozenset(t.LOUSE)
TAG='+ordinary-louse-and-struck-creature-clocks-v2'
def classify(group,k,actor):
    if len(group)==2 and set(group)<=LOUSES:
        fields=t.status(actor)
        if len(fields)==1 and next(iter(fields)) in (t.POISON,t.WEAK):return next(iter(fields))
    return t.classify(group,k,actor)
rules=SimpleNamespace(**dict(vars(t),source=bind(t.source,classify=classify)))
wrap=earlier.with_rules(rules,TAG,(Path(__file__),))
def controls(parent):
    names=dict(previous.NAMES)
    by_type=dict(zip(t.LOUSE,('FuzzyLouseDefensive','FuzzyLouseNormal'),strict=True))
    for pair in product(t.LOUSE,repeat=2):names[pair]=tuple(by_type[m] for m in pair)
    return bind(previous.controls,remember=bind(previous.remember,timers=rules),event=bind(previous.event,NAMES=names))(parent)
def receipt_parent(parent):
    def allowed(monster,slot,field):
        return (monster in LOUSES and slot in (0,1) and field in (t.POISON,t.WEAK)) or old_receipts.allowed(monster,slot,field)
    return bind(old_receipts.with_parent,allowed=allowed)(parent)
runtime,geometry,SilentA20=compose(earlier.base,(wrap,))
make_engine,make_session,interface_signature,checks=runtime.make_engine,runtime.make_session,runtime.interface_signature,runtime.checks
