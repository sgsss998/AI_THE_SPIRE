"""Build a portable history of seed values already seen by public development and directed tests."""
import json
from pathlib import Path

from ..campaign import HERE, R6, RUNS, read, sha
from .gate import u64

KEYS = {"seed","seed_u64","seed_signed","seed_unsigned","original_seed","seed64"}
LISTS = {"seeds","seeds_u64","seeds_unsigned","development_seeds"}


def extract(doc):
    if isinstance(doc,dict):
        for key,value in doc.items():
            if key in KEYS and (type(value) is int or isinstance(value,str) and value.lstrip("-").isdigit()):
                n=int(value)
                if -(1<<63)<=n<(1<<64):
                    yield u64(n)
            elif key in LISTS and isinstance(value,list):
                for item in value:
                    if type(item) is int:
                        yield u64(item)
                    elif isinstance(item,dict):
                        yield from extract(item)
            elif isinstance(value,(dict,list)):
                yield from extract(value)
    elif isinstance(doc,list):
        for value in doc:
            if isinstance(value,(dict,list)):
                yield from extract(value)


def inventory():
    root = HERE.parents[1]
    seen = set()
    sources = {}
    def track(file,seeds):
        found=set(seeds)
        if found:
            sources[str(file.relative_to(root))]=sha(file)
            seen.update(found)
    prior=R6/"fresh/SEEDS_BEFORE.json"
    track(prior,map(u64,read(prior)["seeds_u64"]))
    for r in (4,6):
        f=R6.parent/f"sa_calibration_round{r}/fresh/SEED.json"
        track(f,[u64(read(f)["signed"])])
    f=R6/"regression/RESULT.json"
    track(f,(u64(r["seed"]) for r in read(f)["records"]))
    for f in sorted(RUNS.glob("*/manifest.json")):
        # Earlier formal cohorts remain retired, even after a failed freeze.
        track(f,(u64(j["seed"]) for j in read(f)["jobs"]))
    for directory in sorted(HERE.iterdir()):
        if not directory.is_dir() or directory.name in ("runs","regression","retail","acceptance","__pycache__"):
            continue
        for f in sorted(directory.rglob("*.json")):
            track(f,extract(read(f)))
    return dict(seeds_u64=sorted(seen),sources=sources)


if __name__=="__main__":
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output",type=Path,required=True)
    dest=cli.parse_args().output
    data=inventory()
    encoded=json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2)+"\n"
    if dest.exists() and dest.read_text()!=encoded:
        raise ValueError("A versioned inventory cannot overwrite a different prior snapshot")
    dest.write_text(encoded)
    print(len(data["seeds_u64"]),"seeds in",len(data["sources"]),"pieces of development evidence")
