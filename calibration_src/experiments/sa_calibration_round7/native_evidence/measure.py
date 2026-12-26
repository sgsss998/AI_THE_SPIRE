"""Preserve a formally frozen original sample's first comparison and its complete raw and interpreted evidence."""
from argparse import ArgumentParser
from pathlib import Path
import time
from ..background_native.adjudicate import read,write_json,digest,validate_freeze
from ..seven_runner.register import exclusive
from .compare import adjudicate


def measure(folder,manifest):
    start=read(folder/"START_INPUT.json")
    edition=validate_freeze(Path(start["freeze"]),manifest)
    terminal=folder/"RESULT.json"
    if read(terminal)["status"]!="natural_terminal":raise ValueError("Expected the original natural terminal")
    proof=folder/"FIRST_COMPARISON.json"
    if not proof.exists():
        try:exclusive(proof,dict(at=time.time(),original_result_sha256=digest(terminal)))
        except FileExistsError:pass
    if read(proof)["original_result_sha256"]!=digest(terminal):raise ValueError("Original result changed")
    result=adjudicate(folder,edition,False)
    destination=folder/"COMPARISON.json"
    if destination.exists():
        if read(destination)!=result:raise ValueError("Earlier comparison differs from current recomputation")
    else:exclusive(destination,result)
    return result

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__);cli.add_argument("folder",type=Path);cli.add_argument("--manifest",required=True,type=Path)
    a=cli.parse_args();r=measure(a.folder,a.manifest);print(r["original_inputs"],r["first_problem"])
