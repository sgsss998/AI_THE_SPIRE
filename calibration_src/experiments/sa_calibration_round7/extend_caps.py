"""Keep playing the fixed-policy cases that merely reached their historical comparison limit."""
from argparse import ArgumentParser
from importlib import import_module
from pathlib import Path
import gzip
import json

from experiments.sa_calibration_round5.reference import read,sha,write
from .regression import replay

HERE=Path(__file__).resolve().parent


def run(edition):
    module=import_module(edition)
    sig=module.interface_signature().metadata()
    folder=HERE/"regression"/sig["state_sha256"]
    result=read(folder/"RESULT.json")
    assert sha(folder/"games.jsonl.gz")==result["archive_sha256"]
    with gzip.open(folder/"games.jsonl.gz","rt") as f:
        caps=[r for r in map(json.loads,f) if r["reason"]=="cap"]
    cases=[]
    for old in caps:
        bound=old["cap"]
        while True:
            bound*=2
            case=replay((edition,sig["observation_dimension"],dict(old,cap=bound)))
            assert case["actions"][:len(old["actions"])]==old["actions"]
            if case["reason"]!="cap":
                break
            if bound>=16000:
                raise RuntimeError(f'Unresolved long episode {old["seed"]} at {bound} steps')
        cases.append(dict(seed=old["seed"],old_actions=len(old["actions"]),old_floor=old["engine_floor"],
            new_actions=len(case["actions"]),new_floor=case["engine_floor"],outcome=case["reason"],page=case["page"],
            remaining_actions=case["actions"][len(old["actions"]):],final_action_sha256=case["action_sha256"]))
    write(folder/"CONTINUED_CAPS.json",dict(interface=sig,original_archive_sha256=result["archive_sha256"],cases=cases))
    print([(r["seed"],r["new_actions"],r["new_floor"],r["outcome"]) for r in cases])


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("edition")
    run(p.parse_args().edition)
