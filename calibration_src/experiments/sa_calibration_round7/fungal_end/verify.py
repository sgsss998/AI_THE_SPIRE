"""Verify the unique end turn from the old spore case with the installed original card rules."""
from dataclasses import replace
from pathlib import Path
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from .. import city_and_endgame as old, exhausted_and_bottled as edition, campaign
from ..triage import rows
from ..death_family.verify import to,step
from ..wall.verify import legal
from .session import project

HERE=Path(__file__).resolve().parent


def run():
    seed=4535564510540005395
    route=next(r["actions"] for _,r in rows(campaign.RUNS/"discovery-300-v46") if r["seed"]==seed)[:127]
    e,s,f=to(old,seed,route)
    assert f.action_gaps==("spore_full_mask_unverified",) and f.policy_mask is None and legal(f)==[170]
    for offset,value in ((901,1),(1255,0),(17,25),(1256,1)):
        cells=list(f.state.vector);cells[offset]=value
        changed=replace(f,state=replace(f.state,vector=tuple(cells)))
        assert project(changed,e).policy_mask is None
    a,b,c=to(edition,seed,route)
    assert legal(c)==[170] and c.policy_mask==c.supported_actions and not c.action_gaps
    old_next=step(s,f,170);new_next=step(b,c,170)
    assert old_next.state.vector==new_next.state.vector and legal(old_next)==legal(new_next)
    classes=("cards.AbstractCard","cards.green.CloakAndDagger","cards.green.Outmaneuver","powers.SporeCloudPower")
    native=dump(classes)
    enough=native[classes[0]]["hasEnoughEnergy()Z"]
    assert any("EnergyPanel.totalCount" in ln for ln in enough) and any("costForTurn" in ln for ln in enough)
    constructors = {name:native[name]["<init>()V"] for name in classes[1:3]}
    assert all(any("ICONST_1" in s for s in code) for code in constructors.values())
    assert "onDeath()V" in native[classes[3]]
    entries={classes[0]+".hasEnoughEnergy":enough,classes[3]+".onDeath":native[classes[3]]["onDeath()V"],**constructors}
    campaign.write(HERE/"RESULT.json",dict(seed=seed,prefix=route,old_mask_known=False,new_mask_known=True,
        full_menu=legal(c),energy=c.state.vector[901],hand=[(c.state.vector[i],c.state.vector[i+2]) for i in (1253,1259)],
        original_game=RETAIL,original_methods={k:sha256("\n".join(x).encode()).hexdigest() for k,x in entries.items()},
        next_menu=legal(new_next),next_hp=new_next.state.vector[0],failed_negative_checks=0))

if __name__=="__main__":run()
