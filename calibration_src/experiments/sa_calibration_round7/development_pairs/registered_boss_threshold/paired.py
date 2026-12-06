"""Replay the two actual development prefixes and send a physical Strike to each surviving slime."""
from . import edition,source
from .observer import reader
from ..joint_death_cases.paired import state
from ..following_combat.capture import legal,step
from ..gremlin_thieves.probe import FIELD
from ...ordinary_pairs.horn import cards
from . import session
from experiments.sa_calibration_round3.death.split import split_markers

def native(row):
    return dict(player_hp=row['hp'],block=row['block'],
                actors=[(m['id'],m['current_hp'],m['max_hp'],m['is_gone']) for m in row['actors']])
def run(i,fixture=True):
    e,s,f=source.at(i,edition)
    rows=source.campaign.read(source.HERE/f'HISTORICAL_{i}-native.json')['rows'] if fixture else None
    if fixture:reader().strikes(e._source._env)
    history=[]
    for j,action in enumerate((170,10,30,None) if fixture else (170,None)):
        public=state(f)
        controls=legal(f)
        if rows:
            expected=native(rows[j])
            assert public==expected,(i,j,public,expected)
        print(i,j,public,controls,f.action_gaps,flush=True)
        item=dict(public=public,controls=controls,physical_action=action,gaps=list(f.action_gaps))
        if rows:
            game=rows[j]
            v=f.state.vector
            assert v[FIELD['energy']]==game['energy'] and v[FIELD['turn']]+1==game['turn']
            intents=session.ordinary.schema()['enums']['Intent']
            forecasts=[]
            for idx,(r,m) in enumerate(zip(session.base.ROWS(v),game['actors'])):
                want=(intents[m['intent']]+1,max(0,m['move_adjusted_damage']),max(0,m['move_hits']) if m['move_adjusted_damage']>=0 else 0)
                assert r[7:10]==want,(i,j,r[7:10],want)
                powers={p['id']:p['amount'] for p in m['powers']}
                assert bool(split_markers(v)[idx])==('Split' in powers) and powers.get('Split',-1)==-1
                assert r[session.POISON]==powers.get('Poison',0)
                forecasts.append(want)
            item.update(energy=game['energy'],turn=game['turn'],intents_and_damage=forecasts)
            if j:
                ids=[e._source._backend.CARD_IDS[card[0]-1] for card in cards(e)[0]]
                assert ids==[c[0] for c in game['hand']]==['Strike_G']*len(ids),(i,j,ids,game['hand'])
                item['hand']=ids
        history.append(item)
        if j>0:
            assert controls and not f.action_gaps and f.policy_mask==f.supported_actions
            if fixture:
                assert {t for t in range(5) if 10+10*t in controls}=={0,2}
        if action is not None:f=step(s,f,action)
    return history
if __name__=='__main__':
    import sys
    for arg in sys.argv[1:] or ('759','1034'):
        i=int(arg)
        paired={'registered':run(i,False),'two_target_strikes':run(i),'runtime':edition.interface_signature().state_sha256,
                'original':source.campaign.sha(source.HERE/f'HISTORICAL_{i}-native.json')}
        source.campaign.write(source.HERE/f'PAIRED_{i}.json',paired)
