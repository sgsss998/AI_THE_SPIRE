"""Expose physical bindings after a proven Dash+ casualty and one Gremlin Horn trigger."""
from dataclasses import replace
from ..following_combat.session import CARDS, decision_pages
from ..registered_louse_choke import session as louse
from ...ordinary_pairs import horn, horn_shuffle

battle = louse.battle
SENTRY = battle.MONSTERS['SENTRY'] + 1
DASH = CARDS['DASH'] + 1

def install_engine(engine):
    return engine

def confirmed_kill(previous, frame, action, old_piles, piles, old_rng, rng):
    old, new = previous.state.vector, frame.state.vector
    target, slot = divmod(action-10, 10)
    hand, discard, draw = old_piles[:3]
    after_hand, used, remaining = piles[:3]
    if not draw or slot >= len(hand) or old_rng != rng:
        return False
    card = hand[slot]
    if card[0] != DASH or card[2:6] != (1,2,2,0):
        return False
    before, after = louse.ROWS(old), louse.ROWS(new)
    if any(a != b for j,(a,b) in enumerate(zip(before,after)) if j != target):
        return False
    victim, corpse = before[target], after[target]
    return (victim[6] and victim[3] == 0 and 0 < victim[1] <= 13 and not any(victim[10:])
            and not corpse[6] and corpse[4] and not corpse[1] and not any(corpse[10:])
            and old[:3] == new[:3] and old[902] == new[902] and new[900] == old[900]+13
            and new[901] == old[901]-1 and after_hand == hand[:slot]+hand[slot+1:]+draw[-1:]
            and used == discard+(card,) and remaining == draw[:-1])

def install(owner):
    pages = decision_pages(owner)
    back = pages._backing
    downstream = pages._publish
    if pages._source is not None or getattr(pages,'_sentry_dash_horn',False):
        raise ValueError('Install on a fresh session')
    previous = None
    confirmed = None

    def publish(frame):
        nonlocal previous,confirmed
        before, saved = pages._source, previous
        previous = None
        result = downstream(frame)
        raw, env, v = back._raw, back._source._env, frame.state.vector
        rows = louse.ROWS(v)
        roster = tuple((r[0],r[2]) for r in rows if r[0])
        if (frame.done or frame.page != 'DELEGATED' or v[5:8] != (20,9,1)
                or len(roster) != 3 or any(r[0] != SENTRY for r in roster)
                or horn.HORN not in v[32:112:2] or raw is not back._source._current
                or raw.engine_steps != frame.engine_steps):
            confirmed = None
            return result
        key = (tuple(v[3:8]),roster)
        dead = louse.dead_slots(rows)
        if not dead and result.policy_mask == result.supported_actions and not result.action_gaps:
            if any(c[0] == DASH for c in horn.cards(back)[0]):
                previous = (frame,key,horn.cards(back),horn_shuffle.stream(env))
        if len(dead) != 1:
            confirmed = None
            return result
        action = getattr(pages,'_last_action',None)
        if (saved and saved[0] is before and saved[1] == key and before.engine_steps+1 == frame.engine_steps
                and type(action) is int and 10 <= action < 40 and (action-10)//10 == dead[0]
                and before.supported_actions[action]
                and confirmed_kill(before,frame,action,saved[2],horn.cards(back),saved[3],horn_shuffle.stream(env))):
            confirmed = (key,dead)
        if (confirmed != (key,dead) or result.action_gaps != ('death_boundary_unknown',)
                or frame.action_gaps or frame.policy_mask != frame.supported_actions):
            return result
        witness = battle.r3.ordinary.observer().inspect(env)
        if (witness['physical_order'] != [0,1,2] or witness['alive'] != 2 or witness['input'] != 1
                or not witness['undecided'] or any(witness[k] for k in ('over','queue','card_queue','turn_ended','end_queued'))
                or any(m[k] for m in witness['rows'] for k in ('escaping','half_dead','will_escape'))
                or not battle.checked_bindings(frame,raw,env,set(dead),False)):
            return result
        pages.phase = battle.r3.phase.CLEAR
        pages._current = replace(result, supported_actions=frame.supported_actions,policy_mask=frame.policy_mask,action_gaps=())
        return pages._current
    pages._publish = publish
    pages._sentry_dash_horn = True
    return owner
