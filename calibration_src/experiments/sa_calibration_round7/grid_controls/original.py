"""Summarize the actual three screens surrounding each recorded permanent-deck selection."""
from collections import Counter
import json
from experiments.policy_grid_integration.verify import ARCHIVE, HERE as LEGACY
from experiments.sa_calibration_round6.reference import read, write, sha
from .survey import HERE


def run():
    cases = read(LEGACY/"RECEIPTS.json")["results"]
    sources = {c["source"]:sha(ARCHIVE/c["source"]) for c in cases}
    samples = []
    for path in sources:
        series = [c for c in cases if c["source"]==path]
        wanted = {seq for c in series for seq in c["sequences"][:3]}
        rows = {}
        with (ARCHIVE/path).open() as handle:
            for line in handle:
                row=json.loads(line)
                if row["sequence"] in wanted:
                    rows[row["sequence"]]=row
        for c in series:
            observed=[]
            for stage,n in enumerate(c["sequences"][:3]):
                row=rows[n]
                raw=row["raw"]
                g=raw["game_state"]
                belt=[(p["id"],p["can_use"],p["can_discard"]) for p in g["potions"]]
                commands=set(raw["available_commands"])-{"key","click","wait","state","potion"}
                if stage==0:
                    assert commands==({"choose","cancel"} if c["origin"]=="rest" else {"choose"})
                elif stage==1:
                    assert commands=={"confirm","cancel"} and g["screen_state"]["confirm_up"]
                else:
                    assert commands==({"proceed"} if c["origin"]=="rest" else {"choose"})
                observed.append(dict(sequence=n,original=row["raw_hash"],page=g["screen_type"],
                    choices=g.get("choice_list",[]),buttons=sorted(commands),potions=belt))
            samples.append(dict(origin=c["origin"],frames=observed))
    assert len(samples)==13
    write(HERE/"ORIGINAL.json",dict(sources=sources,origins=dict(Counter(r["origin"] for r in samples)),cases=samples))
    print(len(samples), "original selections", 3*len(samples), "frames")


if __name__=="__main__":
    run()
