"""Keep the original Secret Weapon choices when a separate ordinary monster lies dead."""
from dataclasses import replace
from ...draw_attack import session as weapon
from ...death_family import session as fight
from .retained_split import decision_pages


def attach(owner):
    pages = decision_pages(owner)
    previous = pages._publish

    def publish(frame):
        before = pages._source
        out = previous(frame)
        if (before is None or before.done or frame.done or frame.page != weapon.GRID or
                out.action_gaps != ('death_boundary_unknown',) or any(out.supported_actions) or
                frame.action_gaps or frame.supported_actions != frame.policy_mask or
                before.page != 'DELEGATED' or before.state.vector[3:10] != frame.state.vector[3:10]):
            return out
        engine = pages._backing
        raw = engine._raw
        if raw is not engine._source._current or raw.engine_steps != frame.engine_steps:
            return out
        played = getattr(pages, '_last_action', None)
        if (not isinstance(played, int) or not 0 <= played < 10 or
                before.state.vector[1253 + 6*played] != weapon.WEAPON):
            return out
        menu = getattr(engine, '_r7_skill_grid', None)
        if not menu or menu[0] is not raw or frame.state.vector[993:1253] != raw.raw_base[993:1253]:
            return out
        check = weapon.menu(engine, replace(frame, page='DELEGATED'))
        if not check or check != menu:
            return out
        controls = {weapon.choice_action(i) for i in range(len(menu[2]))}
        if controls != {i for i, value in enumerate(frame.supported_actions) if value}:
            return out
        state = fight.r3.ordinary.observer().inspect(engine._source._env)
        dead = fight.casualties(frame, state)
        if not dead or not dead[0] or dead[1] or state['input'] != 2 or state['queue'] != 1:
            return out
        pages.phase = fight.r3.phase.CLEAR
        pages._current = replace(out, supported_actions=frame.supported_actions, policy_mask=frame.policy_mask, action_gaps=())
        return pages._current

    pages._publish = publish
    return owner
