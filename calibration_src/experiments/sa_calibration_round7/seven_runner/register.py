"""Seal a clean development version, then register only first, genuinely unseen original starts."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
from os import fsync,link
from pathlib import Path
from random import Random
from tempfile import NamedTemporaryFile
import json
import secrets

from .. import campaign
from ..background_native import adjudicate
from ..acceptance import gate
from . import campaign as runner
from . import gate as wide_gate


def exclusive(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent) as tmp:
        json.dump(value,tmp,ensure_ascii=False,indent=2,allow_nan=False)
        tmp.write("\n")
        tmp.flush()
        fsync(tmp.fileno())
        link(tmp.name,path)


def seal(root,suite,dossier,release,commit,mapping,destination):
    check=wide_gate.evaluate(root,suite,dossier,"prefreeze")
    if not check["ready_to_freeze"]:
        raise ValueError("Unresolved development evidence: "+str(check["blockers"]))
    env=runner.environment(campaign.read(dossier)["edition"])
    if env!=campaign.read(dossier)["environment"]:
        raise ValueError("Candidate and reviewed runner differ")
    files=campaign.read(mapping)
    required={str((campaign.HERE/k).relative_to(root)) for k in env["runner_sources"]}
    required.update(str(q.resolve().relative_to(root)) for q in (suite,dossier))
    if not required<=files.keys():
        raise ValueError("Release mapping omits the tested runner, suite, or dossier")
    inputs={name:gate.hashfile(gate.local(root,name)) for name in files}
    gate.validate_commit(release,commit,inputs,files)
    data=dict(schema="r7-sa-freeze-v1",created_utc=datetime.now(timezone.utc).isoformat(),
              freeze_id=secrets.token_hex(32),release_commit=commit,edition=env["entry"],environment=env,
              suite=str(suite.resolve().relative_to(root)),suite_sha256=gate.hashfile(suite),
              input_hashes=inputs,gates=dict(release_files=files,prefreeze=check))
    exclusive(destination,data)


def make_jobs(count,history,natives,salt):
    if len(natives)!=3 or set(natives)!={0,3333,9999} or count!=10000:
        raise ValueError("Expected the three preregistered original slots")
    used={gate.u64(k) for k in history}
    seeds=[gate.u64(item["seed"]) for item in natives.values()]
    if len(set(seeds))!=3 or set(seeds)&used:
        raise ValueError("A registered original overlaps an earlier game")
    used.update(seeds)
    rng=Random(salt)
    jobs=[]
    for i,strategy in enumerate(runner.assignments(count,natives)):
        if i in natives:
            jobs.append(dict(index=i,strategy=strategy,**natives[i]))
            continue
        seed=rng.getrandbits(64)
        while seed in used:
            seed=rng.getrandbits(64)
        used.add(seed)
        jobs.append(dict(index=i,seed=seed,strategy=strategy))
    return jobs


def register(root,suite,freeze,folder,cap):
    if folder.parent.resolve()!=campaign.RUNS or not folder.name.startswith("acceptance-") or cap<=0:
        raise ValueError("Expected a separate acceptance run directory and positive cap")
    if (folder/"manifest.json").exists():
        raise ValueError("Already registered; resume with the acceptance runner")
    config=gate.parse_suite(campaign.read(suite))
    frozen=campaign.read(freeze)
    adjudicate.validate_freeze(freeze)
    if frozen["suite_sha256"]!=gate.hashfile(suite) or frozen["environment"]!=runner.environment(frozen["edition"]):
        raise ValueError("The preregistration or candidate changed")
    history=gate.seeds_from_sources(root,config)
    if not gate.existing_development(root)<=history:
        raise ValueError("Historical inventory is incomplete")
    for previous in campaign.RUNS.glob("*/manifest.json"):
        history.update(gate.u64(j["seed"]) for j in campaign.read(previous)["jobs"])
    natives={}
    launches=set()
    for slot in config["native_slots"]:
        source=gate.local(root,slot["folder"])
        start=campaign.read(source/"START_INPUT.json")
        result=campaign.read(source/"RESULT.json")
        if (start["begun"]<gate.timestamp(frozen["created_utc"]) or start["launch_id"] in launches
                or start["freeze_sha256"]!=gate.hashfile(freeze)):
            raise ValueError("Reused native launch or original belonging to another freeze")
        _,_,proof=adjudicate.check_original(source,False)
        if proof["seed"]!=gate.u64(result["seed"]):
            raise ValueError("Original seed does not match its journal")
        launches.add(start["launch_id"])
        natives[slot["index"]]=dict(seed=proof["seed"],native_trace_sha256=proof["journal_sha256"],original_folder=slot["folder"])
    jobs=make_jobs(config["acceptance_games"],history,natives,frozen["freeze_id"])
    data=dict(created=datetime.now(timezone.utc).isoformat(),purpose="acceptance",cap=cap,
              environment=frozen["environment"],input_hashes=frozen["input_hashes"],freeze_sha256=gate.hashfile(freeze),
              release_commit=frozen["release_commit"],jobs=jobs)
    exclusive(folder/"manifest.json",data)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("seal","register"))
    cli.add_argument("--suite",type=Path,required=True)
    cli.add_argument("--freeze",type=Path,required=True)
    cli.add_argument("--dossier",type=Path)
    cli.add_argument("--release",type=Path)
    cli.add_argument("--commit")
    cli.add_argument("--mapping",type=Path)
    cli.add_argument("--folder",type=Path)
    cli.add_argument("--cap",type=int,default=2000)
    a=cli.parse_args()
    project=campaign.HERE.parents[1]
    if a.mode=="seal":
        if not all((a.dossier,a.release,a.commit,a.mapping)):cli.error("Missing development or release inputs")
        seal(project,a.suite,a.dossier,a.release,a.commit,a.mapping,a.freeze)
    else:
        if not a.folder:cli.error("Missing formal batch location")
        register(project,a.suite,a.freeze,a.folder,a.cap)
