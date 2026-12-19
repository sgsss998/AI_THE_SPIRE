"""Bind the resource receipt in the engine and correct display counts after raw-mask validation."""
from experiments.event_result_frontiers193.session import EventResourcesMixin, checked_options
from experiments.shining_result_frontiers193.session import ShiningResultMixin, eligible_slots
from experiments.golden_loot193.session import IdolSetup


def displayed_slots(v):
    if v[6] != 1:
        return ()
    options = checked_options(v)
    if options:
        return options[1]
    return (0,1) if eligible_slots(v) else ()


class CurrentEventSetup(ShiningResultMixin, EventResourcesMixin, IdolSetup):
    def _capture(self, source):
        if source.state.vector[6] == 1:
            # Raw event offers are bound to a digest further up the A193 adapter.
            # The policy-facing count can be corrected once the bindings have been checked.
            return IdolSetup._capture(self,source)
        return super()._capture(source)
