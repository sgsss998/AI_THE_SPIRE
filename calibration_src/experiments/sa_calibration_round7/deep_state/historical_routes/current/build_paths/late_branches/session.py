"""Keep the physical Nightmare hand and the optional Fairy bottle available beside dead Cultists."""
from dataclasses import replace
from numbers import Integral

from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError
from experiments.sa_calibration_round7.combat_edges.last_stops.choices import session as picker
from experiments.sa_calibration_round7.selection_inventory import belt
from ..fairy.session import FAIRY
from ...awakened import session as companions

FAMILY = companions.fight


def roster(frame, witness):
    rows = witness['rows']
    if (tuple(r['id'] for r in rows) != companions.NAMES or witness['input'] != 2
            or witness['queue'] != 1 or rows[2]['powers'].get('CURIOSITY')
            or not rows[2]['targetable']):
        return False
    return companions.CHECK(frame,witness) == ([0,1],[])


def selection(e, m):
    if (m is None or m.task != 'NIGHTMARE' or m.layout is None or m.raw is not e._raw
            or m.raw is not e._source._current or m.raw.engine_steps != e._source._env.steps):
        return None
    raw = m.raw
    v = raw.raw_base
    if (v[4:9] != (3,20,9,1,7) or raw.choice_metadata['selection']['task_name'] != m.task
            or tuple(v[j] for j in (993,1045,1097)) != tuple(FAMILY.MONSTERS[n]+1 for n in companions.NAMES)
            or v[994] != 0 or v[1046] != 0 or v[1098] <= 0 or v[1102] or not v[1103]
            or tuple(v[17+int(v[16]):22]) != (0,)*(5-int(v[16]))):
        return None
    slots = {i:k for i,k in enumerate(v[17:22]) if k}
    if (any(kind != FAIRY for kind in slots.values()) or picker.cards(e) != m.objects
            or len(m.layout.ranks()) != len(m.objects[0])):
        return None
    return slots


def install(engine):
    display = engine._remaining_choice_frame
    dispatch = engine.step
    def show(m):
        frame = display(m)
        if frame.page != picker.HAND_PAGE:
            return frame
        slots = selection(engine,m)
        if slots is None or not slots or frame.action_gaps != ('combat_selection_inventory_unverified',):
            return frame
        mask = tuple(ok or i-105 in slots for i,ok in enumerate(frame.supported_actions))
        engine._current = replace(frame,supported_actions=mask,policy_mask=mask,action_gaps=())
        return engine._current
    def play(action,*,frame_id,action_version):
        with engine._lock:
            frame = engine._current
            if (not isinstance(action,Integral) or isinstance(action,bool) or not 105 <= action < 110
                    or frame is None or frame.page != picker.HAND_PAGE):
                return dispatch(action,frame_id=frame_id,action_version=action_version)
            m = engine._remaining_menu
            slots = selection(engine,m)
            n = action-105
            if slots is None or n not in slots:
                return dispatch(action,frame_id=frame_id,action_version=action_version)
            if frame.frame_id != frame_id:
                raise StaleFrameError('Nightmare selection has changed')
            if action_version != frame.action_version or not frame.supported_actions[action]:
                raise InterfaceMismatch('Fairy is unavailable in this Nightmare selection')
            raw = m.raw
            belt.kernel().apply(engine._source._env,raw.engine_steps,int(raw.raw_base[26]),n,int(slots[n]),False)
            new,after = engine._refresh(raw,75+n)
            expected = list(raw.raw_base)
            expected[17+n] = 0
            if tuple(expected) != new.raw_base or picker.cards(engine) != m.objects:
                raise InterfaceMismatch('Discarding Fairy changed a card or pending Nightmare')
            m.raw,m.base = new,after
            engine._remaining_menu = m
            return show(m)
    engine._remaining_choice_frame = show
    engine.step = play
    return engine


def attach(owner):
    node = owner
    while not isinstance(node,FAMILY.r3.TransitionSession):
        node = next((vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node)),None)
        if node is None:
            raise InterfaceMismatch('No combat decision owner')
    pages = node.pages
    if pages._source is not None or getattr(pages,'_awakened_nightmare',False):
        raise InterfaceMismatch('Install once before reset')
    previous = pages._publish
    def publish(frame):
        before = pages._source
        out = previous(frame)
        v = frame.state.vector
        if (before is None or frame.page != picker.HAND_PAGE or frame.done or frame.action_gaps
                or frame.policy_mask != frame.supported_actions or out.action_gaps != ('death_boundary_unknown',)
                or any(out.supported_actions) or before.state.vector[3:10] != v[3:10]):
            return out
        engine = pages._backing
        m = engine._remaining_menu
        slots = selection(engine,m)
        if slots is None or m.raw.raw_base[993:1253] != v[993:1253]:
            return out
        ranks = m.layout.ranks()
        allowed = set(range(110,110+len(m.layout.remaining))) | {105+i for i in slots}
        if m.layout.selected:
            allowed.update((172,179))
        if (v[2683:2684+len(ranks)] != (2,*ranks) or
                allowed != {i for i,x in enumerate(frame.supported_actions) if x}):
            return out
        witness = FAMILY.r3.ordinary.observer().inspect(engine._source._env)
        if not roster(frame,witness):
            return out
        values = list(out.state.vector)
        for offset in (993,1045):
            if before.state.vector[offset:offset+3] == v[offset:offset+3]:
                values[offset+10:offset+52] = [0]*42
        pages.phase = FAMILY.r3.phase.CLEAR
        pages._current = replace(out,state=replace(out.state,vector=tuple(values)),
                                 supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish = publish
    pages._awakened_nightmare = True
    return owner
