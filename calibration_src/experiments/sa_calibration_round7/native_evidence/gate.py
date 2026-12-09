"""Keep all frozen release, natural ending and independent original checks with a source-backed comparator."""
import json
from pathlib import Path
from argparse import ArgumentParser,REMAINDER
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from ..seven_runner import gate as signed
from . import compare


def validate_original(folder,edition,freeze,job,actions):
    require=signed.require
    start=signed.read(folder/"START_INPUT.json");terminal=signed.read(folder/"RESULT.json")
    require(not start.get("development_archive") and start["seed_argument"] is None,"Expected a new blank-seed game")
    require(signed.hashfile(freeze)==start["freeze_sha256"]==terminal["freeze_sha256"],"Original belongs to a different freeze")
    proof=signed.read(folder/"FIRST_COMPARISON.json")
    require(proof["original_result_sha256"]==signed.hashfile(folder/"RESULT.json"),"Original terminal seal changed")
    end=terminal["terminal"]
    with (folder/"packets.jsonl").open() as stream:
        matches=[p for line in stream if (p:=json.loads(line))["session"]==end["session"] and p["sequence"]==end["sequence"]]
    require(len(matches)==1 and matches[0]["raw_hash"]==end["raw_hash"] and proof["at"]>=matches[0]["at"],
        "First comparison predates the unique terminal capture")
    independent=compare.adjudicate(folder,edition)
    require(signed.same(signed.read(folder/"COMPARISON.json"),independent),"Stored comparison differs from independent recomputation")
    require(independent["passing_in_measured_scope"] and independent["first_problem"] is None and not independent["unbound_or_different"]
        and independent["naturally_replayed"] and independent["checked_original_inputs"]==independent["original_inputs"]>0,
        "Original action, state or natural terminal remains unexplained")
    require(independent["field_group_checks"]>0 and independent["distinct_checked_native_states"]>0,"Empty original comparison")
    require(job["strategy"]=="native_transcript" and signed.u64(job["seed"])==independent["seed"]
        and job["native_trace_sha256"]==independent["journal_sha256"],"Original journal differs from this registered job")
    expected=[]
    for r in independent["rows"]:
        if r["status"]=="executed":expected.append(r["public_action"])
        elif r["status"]!="presentation_ack":raise ValueError("Unresolved original command")
        expected.extend(entry[1] for entry in r.get("incidental_actions",[]))
    require(expected==actions,"Held-out simulator did not use the actual original commands")
    return dict(seed=independent["seed"],launch_id=start["launch_id"],original_steps=independent["original_inputs"],
        replay_actions=len(expected),field_groups=independent["field_group_checks"],original_begun=start["begun"],
        original_terminal=matches[0]["at"],first_comparison=proof["at"])


def training(root,suite,dossier,development,freeze,manifest,release_repo,stats):
    return signed.training(root,suite,dossier,development,freeze,manifest,release_repo,stats,native_check=validate_original)


evaluate=bind(signed.old.evaluate,training=training)

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__);cli.add_argument("mode",choices=("prefreeze","train"))
    cli.add_argument("--project",type=Path,default=Path(__file__).resolve().parents[3])
    for name in ("suite","dossier","freeze","manifest","release-repo","output"):
        cli.add_argument("--"+name,type=Path,required=name in ("suite","dossier"))
    cli.add_argument("--exec-training",nargs=REMAINDER);a=cli.parse_args()
    record=evaluate(a.project,a.suite,a.dossier,a.mode,a.freeze,a.manifest,a.release_repo)
    output=json.dumps(record,ensure_ascii=False,indent=2)+"\n"
    if a.output:a.output.write_text(output)
    print(output,end="");raise SystemExit(signed.old.dispatch(record,a.exec_training,a.project))
