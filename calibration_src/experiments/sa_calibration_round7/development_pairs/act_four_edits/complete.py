"""Compare the complete heart battle and retain the single post-victory acknowledgement explicitly."""
import json,gzip
from .adjudicate import HERE,verify,campaign
from silent_env.observation import schema
def run():
    game,=campaign.read(HERE/'VICTORY_PAIR.json')['results']
    results,=verify('VICTORY_PAIR.json')
    differences=results['unresolved']
    assert differences==[dict(at=13,field='ended',original=False,model=True)],differences
    model=game['states'][-1]['model']
    values=schema()['enums']['GameOutcome']
    outcome=next(name for name,index in values.items() if model['outcome']==index)
    assert model['hp']==1 and model['floor']==56 and model['done'] and 'VICTORY' in outcome
    raw=json.load(gzip.open(HERE/'victory-complete-retail.json.gz'))['rows']
    old=json.load(gzip.open(HERE/'victory-35-retail.json.gz'))['rows']
    def core(row):
        g=row['snapshot']['game_state']
        c=g.get('combat_state',{})
        return g['current_hp'],g['floor'],g['screen_type'],g['gold'],g.get('choice_list',[]),[(x['id'],x['current_hp'],x['intent']) for x in c.get('monsters',[])]
    assert len(raw)==len(old)+1 and [core(r) for r in raw[:-1]]==[core(r) for r in old]
    assert [r['command'] for r in raw[:-2]]==[r['command'] for r in old[:-1]]
    r=raw[-2];g=r['snapshot']['game_state'];t=raw[-1]['snapshot']['game_state']
    assert g['floor']==56 and g['screen_type']=='COMPLETE' and g['room_phase']=='COMPLETE' and not g.get('choice_list',[]) and r['command']=='proceed'
    assert t['floor']==57 and t['current_hp']==g['current_hp']==1 and t['gold']==g['gold'] and t['screen_type']=='GAME_OVER' and t['screen_state']['victory']
    campaign.write(HERE/'HEART_VICTORY.json',dict(physical_actions=13,initial_boss_hp=800,final_player_hp=1,original_at_last_action=g['screen_type'],final_original_screen=t['screen_type'],original_victory=t['screen_state'],original_acknowledgements=1,model=model,model_outcome=outcome,model_acknowledgements=0,checks=results['checks'],final_frame_difference=differences,sources=['victory-35-retail.json.gz','VICTORY_PAIR.json','victory-complete-retail.json.gz']))
if __name__=='__main__':run()
