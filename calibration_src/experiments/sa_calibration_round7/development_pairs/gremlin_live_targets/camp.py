"""Preserve the previously flagged smith decision and the original nine-position numerical model state."""
from .position import HERE,campaign,position
from . import edition,session
from ..following_combat.capture import replay,step,legal
from ..matching_inventory.handoff import snapshot
from experiments.sa_calibration_round2.diagnostic_slime.probe import powers
from experiments.sa_calibration_round3.fresh.replay import hand

def run():
    case=campaign.read(position.MATCH/'followup/6585.json');a=campaign.read(position.HERE/'NATURAL.json')['actions'];e,s,f=replay(edition,case['job'],a[:302]);steps=[]
    for i in range(302,377):
        if i in (302,303,304,305):
            data=snapshot(e,f);steps.append(dict(index=i,action=a[i],page=f.page,gaps=f.action_gaps,legal=legal(f),belt=data['potions'],relics=data['held'],floor=data['floor']))
        if i==305:
            campaign.write(HERE/'CAMP.json',dict(job=case['job'],steps=steps,source_prefix=campaign.sha(position.HERE/'NATURAL.json')));print(steps,flush=True)
        if i==376:
            v=f.state.vector;report=dict(player_hp=v[:3],floor=v[3],turn=v[902]+1,player_powers=powers([],v,898,'player')['model'],hand=hand(f,e),control_rows=[list(x[:13]) for x in session.family.r3.ordinary.rows(v)[:4]],legal=legal(f))
            campaign.write(HERE/'CARD_SOURCE.json',report);print(report,flush=True);return
        f=step(s,f,a[i])
if __name__=='__main__':run()
