"""Independently enumerate A193 public actions at the four original paid-card/Leave frames."""
from hashlib import sha256
import json
from .verify import read,HERE,paired,step,ids,make_session,PaidCardsEngine
from .mask import PaidCardsMaskSession
from experiments.neow_talk_mask193.verify import CM,prove_rules as dialog_methods
from experiments.reward_mask_parity193.verify import retail as reward_methods

def observed_actions(raw,n):
    g=raw['game_state'];ui=n['public_ui'];fields=ui['fields'];diag=n['decision_boundary']['diagnostics']
    assert n['room_class']=='com.megacrit.cardcrawl.neow.NeowRoom' and g['room_type']=='NeowRoom' and n['floor']==g['floor']==0
    assert n['screen_up']==g['is_screen_up'] and n['stable_decision'] and n['decision_boundary']['admissible'] and n['decision_boundary']['kind']=='NONCOMBAT_WAIT'
    assert n['room_phase']==g['room_phase']=='EVENT' and not g.get('combat_state') and not any(diag[x] for x in ('popup_open','peeking','input_pending','auto_closing','screen_blocked'))
    assert [(p['id'],p['can_use'],p['can_discard']) for p in g['potions']]==[('Potion Slot',False,False)]*2 and [p['id'] for p in n['potions']]==['Potion Slot']*2
    assert raw['ready_for_command'] and raw['in_game'] and len(set(raw['available_commands']))==len(raw['available_commands'])
    generic={'key','click','wait','state'}
    if ui['kind']==g['screen_type']=='CARD_REWARD':
        assert set(raw['available_commands'])==generic|{'choose','skip'}
        ss=g['screen_state']
        assert g['is_screen_up'] and ss['bowl_available'] is False and ss['skip_available'] and fields['skippable'] and fields['skip_available'] and fields['skip_button']=={'active':True,'screen_disabled':False,'visible':True}
        cards=fields['offered_cards'];assert len(cards)==3 and len({r['uuid'] for r in cards})==3 and [r['uuid'] for r in cards]==[r['uuid'] for r in ss['cards']]
        assert g['choice_list']==[r['name'].lower() for r in ss['cards']]
        return (110,111,112,177)
    assert ui['kind']==g['screen_type']=='EVENT' and not g['is_screen_up'] and set(raw['available_commands'])==generic|{'choose'}
    assert g['choice_list']==['leave'] and g['screen_state']['event_id']=='Neow Event' and fields['dialogs']==[{'options':[{'is_disabled':False,'msg':'[Leave]','slot':0}],'type':'room','wait_for_input':True}]
    return (110,)
def verify():
    dialog_methods();reward_methods()
    evidence=[]
    for seed,last in ((55,110),(57,177)):
        paired(seed)
        d=HERE.parents[1]/'native_runtime'/f'compact_fixture_paid_card_seed{seed}'
        assert sha256((d/'game/mods/CommunicationMod.jar').read_bytes()).hexdigest()==CM
        s=PaidCardsMaskSession(make_session(PaidCardsEngine()));f=step(s,step(s,s.reset(seed),110),112)
        for index in (2,3):
            obs=d/'fixture_control/observations'/f'{index:04d}';b=read(obs/'bridge_snapshot.json');n=read(obs/'native_payload.json')
            targets=observed_actions(b['raw'],n);m=s.real_action_mask(frame_id=f.frame_id)
            assert tuple(i for i,t in enumerate(m) if t)==targets==tuple(ids(f)) and m==f.policy_mask and not f.action_gaps
            evidence.append(dict(seed=seed,sequence=b['sequence'],page=f.page,targets=targets,commands=b['raw']['available_commands'],oracle_legal_enumerator=n['independent_legal_actions']['status']))
            f=step(s,f,last if index==2 else 110)
    return evidence
if __name__=='__main__':(HERE/'MASK.json').write_text(json.dumps(verify(),indent=2)+'\n')
