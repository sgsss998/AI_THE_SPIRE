"""Exercise the policy-facing environment. Only public actions are supplied to the selector."""
from collections import Counter
from dataclasses import dataclass
from random import Random
from statistics import mean, median

from experiments.action193_grid import CompactPolicySession
from experiments.policy_grid_integration.coverage import choose
from experiments.terminal_metrics.labels import classify
from silent_env.action193 import ACTION_COUNT, POLICY_VERSION
from silent_env.observation import schema


DEFAULT_DECISION_CAP = 300
ENDPOINTS = ("cap", "unsupported", "loss", "act3_win", "heart_win")
TERMINALS = frozenset(("loss", "act3_win", "heart_win"))


def check(condition, message):
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class Episode:
    seed: int
    actions: list
    reason: str
    page: str
    engine_floor: int
    engine_steps: int
    ui_only_actions: int
    incomplete_action_sets: int
    act3_cleared: bool
    heart_killed: bool
    summary_floor: int | None
    cause: tuple


def endpoint(frame, core, *, cap_reached):
    check(type(frame.done) is bool and frame.done == core.done, "Policy and kernel termination differ")
    check(frame.engine_steps == core.steps, "Policy and kernel clocks differ")
    supported = frame.supported_actions
    check(frame.action_version == POLICY_VERSION and len(supported) == ACTION_COUNT
          and len(frame.state.vector) == 3118 and all(type(x) is bool for x in supported),
          "Unknown action coordinates or model geometry")
    if frame.policy_mask is not None:
        check(len(frame.policy_mask) == ACTION_COUNT and all(type(x) is bool for x in frame.policy_mask)
              and all(not enabled or legal for enabled, legal in zip(supported, frame.policy_mask)),
              "Published legal mask and executable actions disagree")
    if frame.done:
        check(core.won != core.lost and not any(core.mask()) and not any(supported)
              and frame.policy_mask is not None and not any(frame.policy_mask),
              "A terminal cannot have pending decisions")
        values = frame.state.vector
        enums = schema()["enums"]["GameOutcome"]
        expected = enums["PLAYER_VICTORY" if core.won else "PLAYER_LOSS"]
        check(values[31] == expected and values[3] == core.floor and values[4] in (1, 2, 3, 4),
              "Published terminal state conflicts with the game result")
        return "terminal"
    check(not core.won and not core.lost, "Live game has already returned an outcome")
    if not any(supported):
        return "unsupported"
    return "cap" if cap_reached else None


def kernel_point(values, steps, legal_count, *, done=False, won=False, encounter=""):
    rooms = schema()["enums"]["Room"]
    room = next((key for key, number in rooms.items() if number + 1 == values[8]), "UNKNOWN")
    return dict(floor=int(values[3]), act=int(values[4]), hp=int(values[0]), in_battle=bool(values[7]),
                steps=steps, legal_count=legal_count, done=done, won=won, room=room, encounter=encounter)


def terminal_or_act_change(core, previous_values, previous_steps, previous_legal_count, backend):
    """Read the audit-only kernel summary after a real outcome or Act change, away from the selector."""
    outcome = core.episode()
    check(core.steps == outcome["steps"] and core.floor == outcome["floor"] and
          core.won == outcome["won"] and core.lost == outcome["lost"] and
          outcome["character"] == "SILENT" and outcome["ascension"] == 20 and outcome["final_act"],
          "Wrong kernel outcome record")
    before = kernel_point(previous_values, previous_steps, previous_legal_count)
    if before["act"] >= 3 and before["room"] == "BOSS" and before["in_battle"]:
        fights = [floor for floor in outcome["path"] if floor["act"] == before["act"]
                  and floor["floor"] == before["floor"] and floor["room"] == "BOSS" and floor["fought"]]
        check(len(fights) == 1, "No unique completed fight for this boss transition")
        encounter_names = backend.ENCOUNTER_NAMES
        matches = [key for key, i in schema()["enums"]["MonsterEncounter"].items()
                   if encounter_names[i] == fights[0]["encounter"]]
        check(len(matches) == 1, "Unrecognized boss fight")
        before["encounter"] = matches[0]
    after = kernel_point(core.observe(), core.steps, sum(map(int, core.mask())), done=core.done, won=core.won)
    return classify(before, after)


def run_episode(seed, *, cap=DEFAULT_DECISION_CAP, wrap=None, engine_factory=CompactPolicySession):
    check(type(seed) is int and seed >= 0 and type(cap) is int and cap >= 0, "Invalid seed or decision cap")
    backing = engine_factory()
    policy = backing if wrap is None else wrap(backing)
    frame = policy.reset(seed, ascension=20, final_act=True)
    core = backing._source._env
    check(core.seed == seed and core.character == "SILENT" and core.steps == 0, "Wrong game at reset")
    rng = Random(seed + 8384)
    actions = []
    partial = ui_steps = 0
    act3 = heart = False
    summary_floor = None
    terminal = None
    while True:
        check(core is backing._source._env, "Rollout changed kernel instance without a reset")
        reason = endpoint(frame, core, cap_reached=len(actions) >= cap)
        if reason:
            if reason == "terminal":
                check(terminal is not None and terminal.terminated, "Missing final accepted transition")
                summary_floor = terminal.native_summary_floor
                reason = terminal.stage
            return Episode(seed, actions, reason, frame.page, int(core.floor), core.steps, ui_steps,
                           partial, act3, heart, summary_floor, tuple(frame.action_gaps))
        options = [i for i, bit in enumerate(frame.supported_actions) if bit]
        action = options[0] if len(options) == 1 else choose(options, rng)
        prior_id = frame.frame_id
        prior_steps = core.steps
        source = backing._source._current
        check(source is not None and source.engine_steps == prior_steps, "Missing bound source frame")
        prior_values = source.raw_base[:32]
        prior_legal_count = sum(source.backend_mask)
        partial += int(frame.policy_mask is None)
        frame = policy.step(action, frame_id=prior_id, action_version=frame.action_version)
        check(frame.frame_id != prior_id and core.steps >= prior_steps, "Action did not consume its decision")
        actions.append(action)
        ui_steps += int(prior_steps == core.steps)
        # An unsupported policy page can suppress its observation. The accepted
        # engine transition still counts if it advanced through the second boss.
        entered_four = False
        if prior_values[4] == 3 and core.steps != prior_steps:
            after_source = backing._source._current
            check(after_source is not None and after_source.engine_steps == core.steps,
                  "Missing post-action source for the Act 3 milestone")
            entered_four = after_source.raw_base[4] == 4
        if core.done or entered_four:
            terminal = terminal_or_act_change(core, prior_values, prior_steps, prior_legal_count, backing._source._backend)
            act3 |= terminal.act3_cleared_this_step
            heart |= terminal.heart_killed_this_step


def summarize(episodes):
    check(bool(episodes) and len({e.seed for e in episodes}) == len(episodes), "Expected distinct started seeds")
    completed = [e for e in episodes if e.summary_floor is not None]
    counts = Counter(e.reason for e in episodes)
    check(all(e.reason in ENDPOINTS and (e.reason in TERMINALS) == (e.summary_floor is not None)
              and (e.reason != "act3_win" or e.act3_cleared) and (e.reason == "heart_win") == e.heart_killed
              for e in episodes), "Episode endpoint and verified game milestones disagree")
    # Endpoint classes are mutually exclusive. A third-act clear belongs to the
    # seed even when the same run later dies, hits its limit, or encounters a gap.
    act3_by_endpoint = Counter(e.reason for e in episodes if e.act3_cleared)
    def metrics(rows):
        floors = [e.summary_floor for e in rows]
        if not floors:
            return None
        return dict(n=len(floors), mean_floor=mean(floors), median_floor=median(floors),
                    act3_clear_fraction=sum(e.act3_cleared for e in rows)/len(rows),
                    heart_win_fraction=sum(e.heart_killed for e in rows)/len(rows))
    return dict(started=len(episodes), completed=len(completed), endpoints=dict(counts),
                endpoint_counts={reason: counts[reason] for reason in ENDPOINTS},
                observed_milestones=dict(act3_cleared=sum(act3_by_endpoint.values()),
                    heart_killed=sum(e.heart_killed for e in episodes),
                    act3_cleared_by_endpoint={reason:act3_by_endpoint[reason] for reason in ENDPOINTS}),
                decisions=sum(len(e.actions) for e in episodes), kernel_steps=sum(e.engine_steps for e in episodes),
                ui_only_decisions=sum(e.ui_only_actions for e in episodes),
                decisions_with_partial_mask=sum(e.incomplete_action_sets for e in episodes),
                completed_subset=metrics(completed), entire_cohort=metrics(completed) if len(completed)==len(episodes) else None)
