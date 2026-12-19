from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from pathlib import Path
from .. import combat_targets_and_loot as old
from ..campaign import RUNS,write
from ..triage import rows
from ..death_family.verify import step
from ..shop_range.audit import POT
from ..wall.verify import legal

HERE=Path(__file__).resolve().parent
GAPS={"serpent_optional_potions_unverified","permanent_upgrade_optional_inputs_unverified","wing_optional_controls_not_verified"}


def sample(game):
    e=old.make_engine();s=old.make_session(e);f=s.reset(game["seed"]);found=[]
    for i,action in enumerate(game["actions"]):
        if set(f.action_gaps)&GAPS:
            v=f.state.vector
            found.append(dict(seed=game["seed"],index=i,page=f.page,gaps=f.action_gaps,legal=legal(f),
                screen=v[6],event=v[9],held=[POT[int(k)] if k else None for k in v[17:17+int(v[16])]],
                prefix=game["actions"][:i],next=action,raw_mask=[k for k,b in enumerate(e._raw.backend_mask) if b]))
        f=step(s,f,action)
    return found


def main():
    cohort=[r for _,r in rows(RUNS/"discovery-300-v34") if set(r["action_gap_counts"])&GAPS]
    with ProcessPoolExecutor(2) as pool:
        records=[x for group in pool.map(sample,cohort) for x in group]
    write(HERE/"SURVEY.json",records)
    print(Counter((x["page"],tuple(x["held"])) for x in records))

if __name__=="__main__":main()
