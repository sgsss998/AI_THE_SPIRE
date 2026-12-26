"""Execute the original command from a matching hand on the true from-start simulation state."""
from .position import HERE,campaign,position
from . import edition,coordinates,session
from ..following_combat.capture import replay,step,legal
from experiments.sa_calibration_round3.fresh.replay import hand,card

def run():
    data=campaign.read(HERE/'ORIGINAL_DASH.json');initial,end=data['rows'];g=initial['native'];original=end['native']
    case=campaign.read(position.MATCH/'followup/6585.json');acts=campaign.read(position.HERE/'NATURAL.json')['actions']
    e,s,f=replay(edition,case['job'],acts);command=initial['input'];model=coordinates.retail_action(command,g,f,e)
    assert model==30 and coordinates.retail_command(model,g,f,e)==command
    audit={};lookup=coordinates.live_rows(g,f,e);assert lookup=={0:0,1:1,4:2,8:3}
    for native,model_row in lookup.items():
        for card_row in (0,4):
            cmd=f'play {card_row+1} {native}';aid=coordinates.retail_action(cmd,g,f,e)
            assert aid==coordinates.encode('play',card_row,model_row) and coordinates.retail_command(aid,g,f,e)==cmd
            audit[cmd]=aid
    after=step(s,f,model)
    raw_after=original['combat_state'];rows=session.family.r3.ordinary.rows(after.state.vector)[:4]
    diffs={}
    for name,actual,model_value in [('hp',[m['current_hp'] for i,m in enumerate(raw_after['monsters']) if i in lookup],[r[1] for r in rows]),
            ('block',raw_after['player']['block'],after.state.vector[900]),('energy',raw_after['player']['energy'],after.state.vector[901]),
            ('player_hp',original['current_hp'],after.state.vector[0]),('hand',[card(c) for c in raw_after['hand']],hand(after,e))]:
        diffs[name]=dict(original=actual,model=model_value,matched=actual==model_value)
    assert [k for k,x in diffs.items() if not x['matched']]==['block'] and diffs['block']['original']==4 and diffs['block']['model']==6,diffs
    assert not edition.checks.audit_transition(f,model,after) and not edition.checks.audit_frame(after)
    campaign.write(HERE/'PAIR.json',dict(seed=case['job']['seed'],prefix=376,source_original=campaign.sha(HERE/'ORIGINAL_DASH.json'),
        signature=edition.interface_signature().state_sha256,source_id=command,model_action=model,bidirectional=audit,
        actual_fields=diffs,controlled_fixture_power_order_difference=True,full_original_options_before=initial['commands'],model_options=legal(f)))
    print(command,model,diffs,flush=True)
if __name__=='__main__':run()
