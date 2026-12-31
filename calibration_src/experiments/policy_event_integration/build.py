"""Build one same-capture pybind probe against the preverified stable HAND simulator ABI."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from experiments.policy_backend_hand_order.candidate import PINNED_BUILD, PINNED_SHA, ROOT

HERE = Path(__file__).resolve().parent
IMPL = ROOT/"experiments/public_event_values/public_event.hpp"
NAME = "_hand_public_event_probe"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build():
    if digest(PINNED_BUILD) != PINNED_SHA:
        raise ValueError("Incorrect HAND ABI receipt")
    hand = json.loads(PINNED_BUILD.read_bytes())
    for src, expected in hand["sources"].items():
        if digest(ROOT/src)!=expected:
            raise ValueError("HAND source mismatch: "+src)
    original = PINNED_BUILD.parent/"sources/sts_public_probe.cpp"
    src = original.read_text()
    target = '    result["selection"] = selection;'
    if src.count(target)!=1 or src.count("PYBIND11_MODULE(sts_public_probe,")!=1:
        raise ValueError("Unsupported source")
    src = src.replace("PYBIND11_MODULE(sts_public_probe,",f"PYBIND11_MODULE({NAME},")
    src = '#include "public_event.hpp"\n'+src.replace(target, '''
    if (!battle && !e.done() && e.gc.screenState == ScreenState::EVENT_SCREEN && e.gc.ascension == 20) {
        switch(e.gc.curEvent) {
        case Event::THE_CLERIC:
        case Event::SHINING_LIGHT:
        case Event::WORLD_OF_GOOP:
        case Event::BIG_FISH: {
            const auto offer = public_event::opening(e);
            py::list rows;
            for (const auto& row : offer.at("options")) {
                py::dict out;
                for (const auto& item : row.items()) out[py::str(item.key())] = item.value().get<int>();
                rows.append(out);
            }
            py::dict out;
            out["options"] = rows;
            out["phase"] = offer.at("phase").get<int>();
            out["choice_slots"] = offer.at("choice_slots").get<std::vector<int>>();
            out["event_id"] = static_cast<int>(e.gc.curEvent);
            selection["reviewed_public_event"] = out;
            break;
        }
        default: break;
        }
    }
''' + target)
    dest = HERE/"build"/str(uuid4())
    dest.mkdir(parents=True)
    patched = dest/(NAME+".cpp")
    patched.write_text(src)
    parent = hand["modules"]["sts_public_probe"]
    out = dest/parent["file"].replace("sts_public_probe",NAME)
    args = parent["args"].copy()
    args[args.index(str(original))] = str(patched)
    args.insert(args.index(str(patched)),"-I"+str(IMPL.parent))
    args[-1] = str(out)
    subprocess.run(args,check=True)
    receipt = dict(parent_sha256=PINNED_SHA,name=NAME,file=out.name,sha256=digest(out),
        sources={str(f.relative_to(ROOT)):digest(f) for f in (Path(__file__),original,IMPL,patched)},
        compiler_args=args,training_eligible=False)
    manifest = dest/"BUILD.json"
    manifest.write_text(json.dumps(receipt,indent=2)+"\n")
    print(manifest.relative_to(HERE),digest(manifest))


if __name__=="__main__":
    build()
