"""Release the minimal original witnesses for the two R7 policy audit cases."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from experiments.sa_calibration_round3.fresh import replay as original

from ..seven_runner import native
from . import known_peer
from .adjudicate import read, rows, write_json
from .compare_reobserved_combat import verify_frame
from .edge_review_receipts import cards
from .offscreen_probe import RETAIL, R6, digest


NAMES = {
    116: "cursorproof", 124: "menuprobe", 153: "orderaudit",
    243: "controlswide", 260: "capture", 334: "combatproof",
}


def signature_cards(items, level):
    return cards(dict(uuid=card["uuid"], id=card["id"], upgrades=card[level]) for card in items)


def snapshot(snap, capture):
    game = snap["raw"]["game_state"]
    deck = cards(game["deck"])
    if deck != signature_cards(capture["master_deck"], "times_upgraded"):
        raise ValueError("Original observers disagree on physical deck instances")
    fields = capture["public_ui"]["fields"]
    row = dict(trace_sequence=snap["sequence"], source_sha256=snap["raw_hash"],
               native_sequence=snap["raw"]["capture_alignment"]["native_record_sequence"],
               stable=capture["stable_decision"], screen=game["screen_type"],
               commands=snap["raw"]["available_commands"], deck=deck)
    if row["screen"] == "GRID":
        screen = game["screen_state"]
        choices = cards(screen["cards"])
        if choices != signature_cards(fields["selection"]["target_group"], "times_upgraded"):
            raise ValueError("Original observers disagree on physical grid slots")
        row.update(grid_slots=choices, confirm_up=screen["confirm_up"])
        controls = capture["public_ui"].get("visible_controls_v1", {})
        if "upgrade_preview_cancel_hidden" in controls:
            row["cancel_button_hidden"] = controls["upgrade_preview_cancel_hidden"]
    return row


def first_battle(archive, journal, trace):
    row = journal[5]
    snap = row["before"]
    cap = original.NATIVE[snap["session"], snap["sequence"]]
    ordered = cards(cap["public_ui"]["visible_controls_v1"]["draw_pile_bottom_to_top"])
    if Counter(c["instance"] for c in ordered) != Counter(
        c["instance"] for c in cards(snap["raw"]["game_state"]["combat_state"]["draw_pile"])
    ):
        raise ValueError("The original observer and bridge disagree on draw members")
    natives = read(archive / "RESULT.json")["native_logs"]
    log, = natives
    records = {c["seq"]: c for c in rows(archive / log) if c["kind"] == "native_public_card_drawn"}
    observed = []
    for seq, expected in zip((53, 55, 57, 59, 61), reversed(ordered[-5:]), strict=True):
        event = records[seq]["data"]
        card, = signature_cards([event["card"]], "upgrades")
        if not event["same_added_and_removed_object"] or card != expected:
            raise ValueError("Original draw moved a different physical card")
        observed.append(dict(native_sequence=seq, card=card, phase=event["phase"],
                             ordinal=event["draw_ordinal_within_call"],
                             same_added_and_removed_object=True))
    return dict(original_trace_sha256=trace, native_log_sha256=natives[log],
                decision=6, before=snapshot(snap, cap), action=row["command"],
                draw_pile_bottom_to_top=ordered, actual_draw_calls=observed)


def ordinary_grid_recording(row):
    return dict(index=row["index"], command=row["command"],
                **{side: snapshot(snap, original.NATIVE[snap["session"], snap["sequence"]])
                   for side in ("before", "after") if (snap := row[side])})


def grid_branch(file, trace, game):
    branch = read(file)
    if branch["steps"] != 2 or branch["original_game"] != RETAIL or branch["original_source_sha256"] != trace:
        raise ValueError("The alternative upgrade has a different source")
    snapshots = branch["states"]
    if len(snapshots) != 3 or snapshots[-1][0] != "confirm":
        raise ValueError("Missing original selection and confirmation")
    log = Path("/private/tmp") / Path(snapshots[0][1]["session"]).name / "commands.jsonl"
    if digest(log) != branch["commands_sha256"]:
        raise ValueError("Original input log changed")
    commands = [r for r in rows(log) if r["command"] not in ("ready", "state")]
    if [r["command"] for r in commands[1:]] != ["choose 0", "choose 0", snapshots[1][0], "confirm"]:
        raise ValueError("Unexpected original control sequence")
    if not commands[0]["command"].startswith("start THE_SILENT 20 "):
        raise ValueError("Alternative upgrade is not a seeded Silent A20 development branch")
    if [r["phase"] for r in commands] != [-1, 1, 2, 2, 3]:
        raise ValueError("Unexpected original input phase")
    frames = []
    for command, snap in snapshots:
        capture = verify_frame(branch["original_records"], snap).payload
        if not capture["independent_legal_actions"]["boundary"]["admissible"]:
            raise ValueError("Original upgrade frame was unsettled")
        fields = snap["raw"]["game_state"]
        if tuple(fields[k] for k in ("seed", "class", "ascension_level")) != (
            game["seed"], game["class"], game["ascension_level"]
        ):
            raise ValueError("The original upgrade is from a different run configuration")
        frames.append(dict(command=command, **snapshot(snap, capture)))
    initial, selected, final = frames
    if (initial["screen"], initial["confirm_up"], selected["screen"], selected["confirm_up"], final["screen"]) != (
        "GRID", False, "GRID", True, "EVENT"
    ):
        raise ValueError("The original upgrade did not follow grid → preview → confirmation")
    archived = [(c["id"], c["upgrades"]) for c in game["deck"]]
    if [(c["card"], c["upgrades"]) for c in initial["deck"]] != archived:
        raise ValueError("The original alternative changed the starting deck")
    index = int(selected["command"].split()[1])
    choice = initial["grid_slots"][index]
    position, = [i for i, c in enumerate(initial["deck"]) if c["instance"] == choice["instance"]]
    goal = [dict(c, upgrades=c["upgrades"] + (i == position)) for i, c in enumerate(initial["deck"])]
    if initial["deck"] != selected["deck"] or final["deck"] != goal:
        raise ValueError("The original upgrade changed an unexpected instance")
    return dict(source_sha256=digest(file), commands_sha256=branch["commands_sha256"],
                issued=[dict(phase=r["phase"], command=r["command"], time=r["time"]) for r in commands[1:]],
                choice_index=index, upgraded_deck_index=position, frames=frames)


def review_branch(file, journal, calls, meta):
    """Use a verified original alternative for the final two prefix inputs."""
    first, second = journal[2:4]
    prior = first["before"]["raw"]
    proof = grid_branch(file, meta["journal_sha256"], prior["game_state"])
    branch = read(file)
    initial = branch["states"][0][1]
    if known_peer.project(initial["raw"]) != known_peer.project(prior):
        raise ValueError("The alternative original starts at a different grid")
    original_native_limit = journal[1]["after"]["raw"]["capture_alignment"]["native_record_sequence"]
    cases = [
        (first, branch["states"][0][1], branch["states"][1], 110 + proof["choice_index"]),
        (second, branch["states"][1][1], branch["states"][2], 172),
    ]
    recorded = journal[:2]
    for old, before, (command, after), action in cases:
        for snap in (before, after):
            key = snap["session"], snap["sequence"]
            original.NATIVE[key] = verify_frame(branch["original_records"], snap).payload
        if (before["raw"]["available_commands"] != old["before"]["raw"]["available_commands"]
                or action not in old["legal"] or command.split()[0] != old["command"].split()[0]):
            raise ValueError("The alternative original exposed a different action menu")
        recorded.append(dict(old, before=before, after=after, command=command, aid=action))
    return recorded, [(seq, call) for seq, call in calls if seq <= original_native_limit], proof


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("development", type=Path)
    parser.add_argument("branch_receipts", type=Path, nargs=2)
    parser.add_argument("output", type=Path)
    parser.add_argument("--edition", required=True)
    args = parser.parse_args()
    from importlib import import_module
    edition = import_module(args.edition)
    result = dict(candidate=edition.interface_signature().state_sha256, original_game_sha256=RETAIL,
                  original_mods={p.name: digest(p) for p in sorted((R6 / "game/mods").glob("*.jar"))
                                 if p.name in ("BaseMod.jar", "CommunicationMod.jar", "NativeGameOracle.jar",
                                               "SettledStateExtension.jar")},
                  sources=[], formal_accepted=0)
    for count, label in NAMES.items():
        archive = args.development / ("sa1207" + label) / "recording"
        journal, _, meta = native.check_original(archive, False)
        if len(journal) != count:
            raise ValueError(f"Development archive {label} has a different length")
        start = read(archive / "START_INPUT.json")
        result["sources"].append(dict(inputs=count, label=label, signed_journal=meta["journal_sha256"],
                                     declaration=digest(archive / "START_INPUT.json"),
                                     seal=digest(archive / "RESULT.json"),
                                     menu_observer=start.get("original_menu_observer_sha256")))
        if count == 116:
            result["draw"] = first_battle(archive, journal, meta["journal_sha256"])
        if count == 153:
            result["grid"] = dict(original_trace_sha256=meta["journal_sha256"],
                                  decisions=[ordinary_grid_recording(row) for row in journal[2:4]],
                                  alternatives=[grid_branch(f, meta["journal_sha256"],
                                                            journal[2]["before"]["raw"]["game_state"])
                                                for f in args.branch_receipts])
    write_json(args.output, result)


if __name__ == "__main__":
    main()
