"""Replay registered fixed jobs through the original worker while keeping the V76 witness and Linux build distinct."""
import argparse
import gzip
import hashlib
import importlib
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile

import probe_runtime as probe

MAC = "83dec2cdcb55d68e34d3288c300047f5c44524cab39f528f5c1703472cc6aa10"
V76 = "d6edc4c023b74c8b6368aecdb6145ad2285cbe31962e2ad9be7449f17269726d"
R6 = "4c9fb48f45c3e837ce4eedfcfe64b88dfb9104c685eb3040b1edcd034d49f03e"
MAC_JOBS = "391b5a7e60421400ff275e25d59aaeb608b9834fd162a98839211a06fd973c6e"
MAC_ROWS = "eed2c5e2f9c27b49fda74242456e2213bf0c49a4f5b7eca4da02e3682e0df397"
MAC_CAPS = "790ead079f3f93de2c47656d972efffb1971d9b075c563cc05e418fb8a6da3aa"
EDITION = f"{probe.PAIR}.{probe.CANDIDATE}.edition"
PARENT = "experiments.sa_calibration_round7.process_room_and_chest"
PATCH = "experiments/sa_calibration_round7/ordinary_pairs/reward_inventory/map_return/integration/edition.py"
CHANGEABLE = {"state_sha256","state_decoder_sha256","action_source_sha256","backend_build_sha256"}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def checked(raw, expected, title):
    if digest(raw) != expected:
        raise ValueError(f"Wrong {title} hash")
    return raw

def encoded(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",",":"), allow_nan=False)+"\n").encode()

def document(path, data):
    """Publish a complete immutable result; concurrent copies must agree byte-for-byte."""
    raw = encoded(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    temp = Path(name)
    try:
        with os.fdopen(fd, "wb") as dst:
            dst.write(raw)
        try:
            os.link(temp, path)
        except FileExistsError:
            if path.read_bytes() != raw:
                raise ValueError(f"Conflicting existing output: {path}")
    finally:
        temp.unlink()

def history():
    hist_file = probe.REPORTS/"physical-v76-regression/process-manifest.json"
    hist = json.loads(checked(hist_file.read_bytes(), V76, "V76 process registration"))
    ref = json.loads(Path(__file__).with_name("v76_openings.json").read_bytes())
    signed = probe.REPORTS/"regression"/MAC
    mac = json.loads(checked((signed/"process-manifest.json").read_bytes(), MAC_JOBS, "Mac process registration"))
    game_raw = checked((signed/"games.jsonl.gz").read_bytes(), MAC_ROWS, "Mac fixed 704 rows")
    published = [json.loads(s) for s in gzip.decompress(game_raw).splitlines()]
    caps = json.loads(checked((signed/"CONTINUED_CAPS.json").read_bytes(), MAC_CAPS, "Mac 11 continuations"))
    if caps["original_archive_sha256"]!=MAC_ROWS or caps["process_registration_sha256"]!=MAC_JOBS:
        raise ValueError("Mac cap archive belongs to a different cohort")
    path = Path(__file__).with_name("fixed_inputs")/"r6-records.json.gz"
    records = json.loads(checked(gzip.decompress(path.read_bytes()), R6, "complete R6 records"))["records"]
    jobs = hist["jobs"]
    if (hist["reference_sha256"]!=R6 or hist["edition"]!=PARENT or hist["interface"]!=ref["contract"]
        or mac["reference_sha256"]!=R6 or mac["source_manifest_sha256"]!=V76 or mac["edition"]!=EDITION
        or mac["interface"]["state_sha256"]!=MAC or jobs!=mac["jobs"] or hist["process_master"]!=mac["process_master"]
        or len(jobs)!=704 or len(records)!=704 or len(published)!=704 or len({r["seed"] for r in records})!=704):
        raise ValueError("Fixed V76, R6 and Mac job identities disagree")
    for i,(job,old,row) in enumerate(zip(jobs,records,published)):
        hashed=hashlib.sha256((hist["process_master"]+"|job="+str(i)).encode()).digest()
        words=[int.from_bytes(hashed[k:k+8],"big") for k in (0,8)]
        moves=digest(json.dumps(old["actions"],separators=(",",":")).encode())
        if (job!={"index":i,"seed":old["seed"],"initial_words":words,"shop_pitch":True}
            or old["action_sha256"]!=moves or old["seed"]!=row["seed"] or old["cap"]!=row["cap"]
            or old["cohort"]!=row["cohort"] or row["process_rng"]["process_initial_words"]!=words
            or not row["process_rng"]["audible_purchase"] or not row["repeat"]["matched"]):
            raise ValueError(f"Invalid fixed process or policy record at index {i}")
    by_index={r["index"]:r for r in caps["cases"]}
    if len(by_index)!=len(caps["cases"]) or set(by_index)!={i for i,r in enumerate(published) if r["reason"]=="cap"}:
        raise ValueError("Incomplete fixed continuation index")
    return hist,ref,mac,records,published,by_index

def verify_parent(reference, runtime, build_dir):
    parent=importlib.import_module(PARENT)
    actual=parent.interface_signature().metadata()
    old=reference["contract"]
    if set(old)!=set(actual) or {k for k in old if actual[k]!=old[k]}-CHANGEABLE:
        raise ValueError("V76 logical interface mismatch")
    for k,v in reference["openings"].items():
        f=parent.make_session().reset(int(k))
        obs=dict(state=digest(b"".join(struct.pack("<d",num) for num in f.state.vector)),
                 mask=digest(bytes(f.supported_actions)),page=f.page)
        if obs!=v:raise ValueError(f"Independent V76 state or actions differ at seed {k}")
    if build_dir is None:
        if platform.system()!="Darwin" or actual!=old:
            raise ValueError("A Linux build requires its own derived V76 equivalence receipt")
        return {"platform":"Darwin","state_sha256":actual["state_sha256"],"verified_openings":list(reference["openings"])}
    record=json.loads((build_dir/"V76_EQUIVALENCE.json").read_bytes())
    profile=build_dir/"runtime"
    expected=dict(historical_state_sha256=old["state_sha256"],linux_state_sha256=actual["state_sha256"],
        reference_source_sha256=digest((probe.PUBLIC/PATCH).read_bytes()),linux_source_sha256=digest((profile/PATCH).read_bytes()),
        checked_frame_seeds=list(reference["openings"]))
    if platform.system()!="Linux" or record!=expected:
        raise ValueError("Current V76 or staged source differs from its independently derived Linux receipt")
    return dict(platform="Linux",**record)

def mismatch(expected, actual):
    if actual==expected:return None
    keys=sorted(k for k in set(expected)|set(actual) if expected.get(k)!=actual.get(k))
    ans={"fields":keys}
    a,b=expected.get("actions"),actual.get("actions")
    if a is not None and b is not None and a!=b:
        ans["first_action_index"]=next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))
    return ans

def replay(runtime, output, start, stop, build=None, history_data=None):
    hist,ref,mac,old,archived,caps=history_data or history()
    parent=verify_parent(ref,runtime,build)
    candidate=importlib.import_module(EDITION)
    fixed=importlib.import_module(EDITION.rsplit(".",1)[0]+".fixed704")
    checked(Path(fixed.__file__).read_bytes(),mac["runner_sha256"],"same-edition fixed worker")
    candidate_sig=candidate.interface_signature().metadata()
    if set(candidate_sig)!=set(mac["interface"]) or {k for k,v in candidate_sig.items() if v!=mac["interface"][k]}-CHANGEABLE:
        raise ValueError("Fixed candidate differs on the platform-independent contract")
    if build is None and candidate_sig!=mac["interface"]:
        raise ValueError("Unexpected local Mac candidate")
    ident=dict(module=EDITION,worker=fixed.__name__+".fixed_play",continuation_worker=fixed.__name__+".play",
        release_commit=subprocess.check_output(["git","-C",str(probe.REPO),"rev-parse","HEAD"],text=True).strip(),
        worker_sha256=mac["runner_sha256"],bridge_sha256=digest(Path(__file__).read_bytes()),parent=parent,
        linux_hand_sha256=(json.loads((build/"STATUS.json").read_bytes())["linux_hand_registry_sha256"] if build else None),
        candidate=candidate_sig["state_sha256"],mac_candidate=MAC,registration_sha256=V76,r6_sha256=R6,mac_rows_sha256=MAC_ROWS)
    name=digest(encoded(ident))
    folder=output/"builds"/name
    document(folder/"REGISTRATION.json",ident)
    summary=[]
    for i in range(start,stop):
        job=hist["jobs"][i];path=folder/"rows"/f"{i:04}.json"
        if path.exists():
            item=json.loads(path.read_bytes())
            if item["job"]!=job or item["build"]!=name or item["index"]!=i:
                raise ValueError(f"Unexpected existing fixed checkpoint {i}")
        else:
            index,row=fixed.fixed_play((EDITION,old[i],job))
            if index!=i or row["seed"]!=job["seed"] or not row["repeat"]["matched"] or row["process_rng"]["process_initial_words"]!=job["initial_words"]:
                raise ValueError(f"Worker returned another job or failed determinism at {i}")
            continuation=fixed.play((EDITION,row,job)) if row["reason"]=="cap" else None
            item=dict(index=i,job=job,build=name,row=row,continuation=continuation)
            document(path,item)
            # Compare the exact saved JSON schema on both a fresh run and a resume.
            item=json.loads(path.read_bytes())
        delta=mismatch(archived[i],item["row"])
        exp,obs=caps.get(i),item["continuation"]
        cap_delta=None if exp==obs else (mismatch(exp,obs) if exp and obs else {"missing_or_extra":True})
        result=dict(index=i,seed=job["seed"],row_sha256=digest(path.read_bytes()),
            matched=delta is None and cap_delta is None,difference=delta,continuation_difference=cap_delta,
            end=obs["outcome"] if obs else item["row"]["reason"],
            incomplete=obs["incomplete_action_sets"] if obs else item["row"]["incomplete_action_sets"])
        summary.append(result)
        print(i,result["end"],"matched" if result["matched"] else (delta or cap_delta),flush=True)
    out=dict(build=name,start_inclusive=start,stop_exclusive=stop,compared=len(summary),matched=sum(v["matched"] for v in summary),
             first_difference=next((v for v in summary if not v["matched"]),None),rows=summary)
    document(folder/f"SHARD_{start:04}_{stop:04}.json",out)
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight",action="store_true",help="verify the complete signed 704 inputs, without playing")
    parser.add_argument("--runtime",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--start",type=int,default=0)
    parser.add_argument("--stop",type=int,default=1,help="exclusive, up to 704")
    parser.add_argument("--linux-hand",type=Path)
    parser.add_argument("--registered-frontier",type=Path)
    args=parser.parse_args()
    inputs=history()
    if args.preflight:
        print(f"Validated 704 registered inputs and {len(inputs[-1])} cap references; played 0 jobs.")
        return 0
    if not __debug__ or not args.runtime or not args.output or not 0<=args.start<args.stop<=704:
        parser.error("require non-optimized Python, --runtime, --output, and 0 <= start < stop <= 704")
    runtime,output=args.runtime.resolve(),args.output.resolve()
    if not runtime.is_dir() or probe.inside(runtime,probe.REPO) or probe.inside(probe.REPO,runtime) or probe.inside(output,probe.REPO) or probe.inside(output,runtime) or probe.inside(runtime,output):
        parser.error("use separate, non-overlapping runtime and evidence directories outside the release checkout")
    output.mkdir(parents=True,exist_ok=True)
    build=None
    if platform.system()=="Linux":
        if not args.linux_hand:parser.error("Linux requires the actual --linux-hand receipt")
        build=Path(tempfile.mkdtemp(prefix="fixed-v76-build-",dir=output))
        status={}
        try:
            probe.run(runtime,build,False,status,args.linux_hand.resolve(),True,args.registered_frontier.resolve() if args.registered_frontier else None)
        finally:
            document(build/"STATUS.json",status)
    elif platform.system()=="Darwin":
        sys.dont_write_bytecode=True
        sys.path[:0]=[str(runtime/n) for n in (".","scripts","src","build","vendor/sts-lightspeed-toolkit")]
    else:parser.error("only Linux and the original Mac reference can run this worker")
    result=replay(runtime,output,args.start,args.stop,build,inputs)
    return int(result["matched"]!=result["compared"])
if __name__=="__main__":sys.exit(main())
