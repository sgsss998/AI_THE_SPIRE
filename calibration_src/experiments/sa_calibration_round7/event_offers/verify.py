"""Recover missed event menu guarantees with original options, independent slots and executable branches."""
import json
import sqlite3
from collections import Counter
from dataclasses import replace
from pathlib import Path
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from .. import campaign,sources_and_offers as edition
from ..death_family.verify import to,step
from ..episode import EVENT
from . import session as menus

HERE=Path(__file__).resolve().parent

def records():
    folder=campaign.RUNS/"discovery-mix-1000-v46"
    with sqlite3.connect(folder/"progress.sqlite3") as db:
        saved=[json.loads(v) for v, in db.execute("select data from episodes where idx<300 order by idx")]
    assert len(saved)==300
    return [(r,r["first_partial"]) for r in saved if r["first_partial"] and not r["first_partial"]["after"]["gaps"]]


def run():
    results=[];distinct=set();probed=[]
    for r,at in records():
        seed=r["seed"];actions=r["actions"][:at["step"]]
        e,s,f=to(edition,seed,actions)
        options=menus.expected(f,e)
        assert options and options=={i for i,x in enumerate(f.supported_actions) if x}
        assert f.policy_mask==f.supported_actions and not f.action_gaps
        v=f.state.vector
        name=EVENT[int(v[9])];ids=[i for i in sorted(options) if i>=110]
        clean=replace(f,policy_mask=None)
        removed=next(iter(ids))
        broken=replace(clean,supported_actions=tuple(x and i!=removed for i,x in enumerate(f.supported_actions)))
        assert menus.project(broken,e).policy_mask is None
        key=(name,tuple(sorted(options)),tuple(v[17:22]))
        results.append(dict(seed=seed,offset=at["step"],event=name,legal=sorted(options),physical=menus.slots(v,menus.EVENTS[int(v[9])]),
            full_before=at["after"]["complete"],full_after=True))
        if key in distinct:continue
        distinct.add(key)
        for aid in sorted(options):
            ee,ss,ff=to(edition,seed,actions);g=step(ss,ff,aid)
            if 105<=aid<110:assert not g.state.vector[17+aid-105] and g.state.vector[:6]==ff.state.vector[:6]
            probed.append(dict(seed=seed,action=aid,next=g.page,next_resources=g.state.vector[:3]))
    original=("events.exordium.GoopPuddle","events.exordium.Cleric","events.exordium.ShiningLight")
    code=dump(original)
    raw_sources={str(path.relative_to(campaign.HERE.parent)):campaign.sha(path) for path in (
        campaign.HERE.parent/"event_result_frontiers193/RETAIL_WORLD_OF_GOOP.json",
        campaign.HERE.parent/"event_result_frontiers193/RETAIL_THE_CLERIC.json",
        campaign.HERE.parent/"shining_result_frontiers193/RETAIL.json")}
    campaign.write(HERE/"RESULT.json",dict(edition=edition.interface_signature().metadata(),samples=results,
        examined_actions=probed,missed_option_prevents_passing=True,retail_game=RETAIL,native_runs=raw_sources,
        original_constructors={n:sha256("\n".join(code[n]["<init>()V"]).encode()).hexdigest() for n in original},
        class_counts=dict(Counter(x["event"] for x in results))))

if __name__=="__main__":run()
