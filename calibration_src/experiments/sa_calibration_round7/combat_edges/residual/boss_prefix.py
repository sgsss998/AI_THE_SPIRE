"""Run historical A20 Boss routes from seed through the public adapter to the first divergence."""
from experiments.sa_calibration_round1.fidelity.boss import check as original
from experiments.sa_calibration_round2.boss.verify_opening import CASES, read_case
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from .. import survey
from . import candidate


def current_map_alignment(raw, frame, engine, session):
    data = original.map_alignment(raw, frame, engine, session)
    # S3122+ stores the Ancient Tea Set's pending charge separately from ordinary counters.
    for row in data["simulator"]["relics"]:
        if row[0] == "ancientteaset" and frame.state.vector[3121]:
            row[1] = -2
    data["differences"] = {
        k: dict(retail=v, simulator=data["simulator"][k])
        for k, v in data["retail"].items()
        if v != data["simulator"][k]
    }
    return data


def run():
    check = _local_dependencies(
        original.check, release=candidate, map_alignment=current_map_alignment
    )
    out = []
    for path, seed, boss_open in CASES:
        r = check(path, seed)
        stop = r["stop"]
        raw, requests = read_case(path, seed)
        k = stop["sequence"]
        g = raw[k]["raw"]["game_state"]
        out.append(
            dict(
                seed=seed,
                archive_boss_floor=raw[boss_open]["raw"]["game_state"]["floor"],
                original_boss_actions=r["historical_boss_actions"],
                completed_simulated_inputs=len(r["replayed_prefix_actions"]),
                boss_inputs_reached=r["replayed_boss_actions"],
                route=r["replayed_prefix_actions"],
                confirmations=r["segmented_confirmation_bridges"],
                first_unmatched=dict(
                    sequence=k,
                    floor=g["floor"],
                    requested=requests[k]["command"],
                    kind=stop["kind"],
                    game_screen=g["screen_type"],
                    model_page=stop["simulator_page"],
                    action=stop["action_id"],
                    legal=stop["supported"],
                    model_gaps=stop["gaps"],
                    differences=stop["differences"],
                    rewards=g.get("screen_state"),
                    relics=[(x["id"], x["counter"]) for x in g["relics"]],
                ),
                archive_sha256=r["source_sha256"],
            )
        )
    return dict(interface=candidate.interface_signature().metadata(), runs=out)


if __name__ == "__main__":
    output = run()
    survey.write(survey.HERE / "residual/BOSS_PREFIXES.json", output)
    print(
        [
            (
                r["seed"],
                r["completed_simulated_inputs"],
                r["first_unmatched"]["sequence"],
                r["first_unmatched"]["model_gaps"],
            )
            for r in output["runs"]
        ]
    )
