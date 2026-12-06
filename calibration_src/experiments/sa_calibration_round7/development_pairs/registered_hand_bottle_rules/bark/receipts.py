"""Record an original discard landing or a smoke escape at their shared contextual wait coordinate."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ....episode import fingerprint
from ....liquid_memories.single.session import PAGE
from ....seven_runner.gate import SHA, require
from ...registered_timer_runtime import campaign as previous
from . import souls


def note(before, action, after, index, geometry):
    shape = geometry.current()
    if action != souls.WAIT:
        return previous.base.runner.old_receipts.note(before, action, after, index)
    if (shape.width, shape.actions) != (3657, 224) or before.action_version != shape.version:
        raise ValueError('Unregistered timing coordinate')
    item = dict(index=index, action=action, source=fingerprint(before).hex(), after=fingerprint(after).hex())
    if before.page in (PAGE, 'DELEGATED') and souls.decode(before.state.vector) is not None:
        pending, selected = souls.decode(before.state.vector)
        expected = souls.wait_next(pending)
        if (after.page != before.page or souls.decode(after.state.vector) != (expected, selected)
                or before.state.vector[:souls.START] != after.state.vector[:souls.START]
                or before.state.vector[souls.START+106:] != after.state.vector[souls.START+106:]
                or before.engine_steps != after.engine_steps or before.frame_id == after.frame_id):
            raise ValueError('Original card landing changed the grid, selected card or physical piles')
        return dict(item, operation='wait_discard_landing', pending=list(pending), remaining=list(expected), selected=selected)
    offset = geometry.smoke_offset(shape)
    ticks, final = before.state.vector[offset], after.state.vector[offset]
    if ticks <= 0 or final != 0:
        raise ValueError('Wait did not finish an original smoke escape')
    return dict(item, operation='wait_escape', ticks=ticks, next_ticks=final)


def build(geometry):
    base = previous.base
    def capture(before, action, after, index):
        return note(before, action, after, index, geometry)
    instrument = bind(base.runner.original_receipts.instrument, note=capture, geometry=geometry)
    tracked = bind(base.tracking.checked_plays, geometry=geometry, runner=SimpleNamespace(instrument=instrument))
    trial = bind(base.runner.original.trial, checked_plays=tracked)
    transcript = bind(base.runner.original.transcript, trial=trial)
    audited = bind(base.tracking.worker, geometry=geometry, trial=trial, transcript=transcript, compare=previous.native_compare)
    return bind(base.worker, audited_worker=audited)


def verify_extra(row, shape, parent_verify):
    receipts = row.get('extended_actions') or []
    if not any(r.get('operation') == 'wait_discard_landing' for r in receipts):
        return parent_verify(row, shape)
    require((shape.width, shape.actions) == (3657, 224) and row.get('model_interface') ==
            dict(version=shape.version, actions=shape.actions, observation=shape.width), 'Different timing contract')
    require([(r['index'], r['action']) for r in receipts] == [(i, a) for i, a in enumerate(row['actions']) if a >= 193],
            'Missing or duplicated original operation')
    for r in receipts:
        if r.get('operation') != 'wait_discard_landing':
            parent_verify(dict(model_interface=row['model_interface'],actions=[r['action']],extended_actions=[dict(r,index=0)]),shape)
            continue
        pending = r.get('pending')
        require(r['action'] == souls.WAIT and SHA.fullmatch(r['source']) and SHA.fullmatch(r['after']) and r['source'] != r['after'],
                'Discard landing did not advance to a new visible frame')
        require(isinstance(pending,list) and 1 <= len(pending) <= souls.MAX_FLIGHTS
                and all(type(i) is int and 0 <= i <= 32767 for i in pending) and len(set(pending)) == len(pending)
                and r.get('remaining') == pending[1:] and type(r.get('selected')) is int and -1 <= r['selected'] < 60,
                'Discard landing changed the wrong card occurrence or mark')
