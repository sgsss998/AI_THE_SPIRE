from hashlib import sha256
import json
from experiments.ordinary_reward_hooks193.audit import RETAIL,JAR,dump
from . import survey

def uuids(cards):return [c['uuid'] for c in cards]
def run():
    assert survey.campaign.sha(JAR)==RETAIL
    rows=[];base=survey.campaign.HERE/'background_native/development'
    for file in sorted(base.glob('random*/recording/ACTIONS.jsonl')):
        records=list(map(json.loads,file.open()))
        for offset,(play,pick,confirm) in enumerate(zip(records,records[1:],records[2:])):
            b=pick['before']['raw']['game_state'];selection=b['screen_state']
            if b['screen_type']!='HAND_SELECT' or not play['command'].startswith('play ') or not pick.get('hand_receipt',{}):continue
            if not confirm.get('hand_receipt',{}).get('confirmed'):continue
            combat=b['combat_state'];mon=[(m['id'],m['current_hp']) for m in combat['monsters']]
            if not any(h==0 for _,h in mon) or not any(h>0 for _,h in mon):continue
            old=play['before']['raw']['game_state'];card=old['combat_state']['hand'][int(play['command'].split()[1])-1]
            if card['id'] not in ('Survivor','Dagger Throw','Acrobatics'):continue
            aft=confirm['after']['raw']['game_state'];who=pick['hand_receipt']['selected'];selected=pick['after']['raw']['game_state']['screen_state']['selected']
            hand=uuids(selection['hand']);prior=uuids(combat['discard_pile']);post=aft['combat_state']
            assert selection['max_cards']==1 and not selection['can_pick_zero'] and who in hand and uuids(selected)==[who]
            assert confirm['hand_receipt']['confirmed']==[who] and confirm['hand_receipt']['observed_destinations'][who]==['discard_pile']
            assert uuids(post['discard_pile'])==prior+[who,card['uuid']] and uuids(post['hand'])==[x for x in hand if x!=who]
            assert [(m['id'],m['current_hp']) for m in post['monsters']]==mon
            rows.append(dict(original=file.parents[1].name,recording_sha256=survey.campaign.sha(file),seed=b['seed'],floor=b['floor'],
                             play=play['index'],choose=pick['index'],confirm=confirm['index'],source_card=card['id'],monsters=mon,
                             chosen_hand_position=hand.index(who),hand=hand,chosen=who,source_uuid=card['uuid'],
                             discard_after=uuids(post['discard_pile']),remaining_hand=uuids(post['hand'])))
    assert len(rows)==6
    code=dump(('cards.green.Survivor','cards.green.DaggerThrow','cards.green.Acrobatics','actions.common.DiscardAction','cards.CardGroup','powers.CurlUpPower'))
    methods={}
    for k,name,args in [('cards.green.Survivor','use',('GainBlockAction','DiscardAction')),('cards.green.DaggerThrow','use',('DamageAction','DrawCardAction','DiscardAction')),('cards.green.Acrobatics','use',('DrawCardAction','DiscardAction')),('actions.common.DiscardAction','update',('moveToDiscardPile',)),('powers.CurlUpPower','onAttacked',('IF_ICMPGE','GainBlockAction'))]:
        body=next(v for n,v in code[k].items() if n.startswith(name+'('));lines='\n'.join(body)
        assert all(word in lines for word in args) and [lines.index(word) for word in args]==sorted(lines.index(word) for word in args)
        methods[k+'#'+name]=sha256(lines.encode()).hexdigest()
    survey.campaign.write(survey.HERE/'ORIGINAL.json',dict(game=RETAIL,live=rows,method_sha256=methods,
        scope='Six completed choices in unmodified recorded Silent A20 runs; physical hand and discard identities from process and independent action receipts. Dagger Throw and Acrobatics queues come from the installed retail methods.'))
    print('retail hand selections',len(rows),flush=True)
if __name__=='__main__':run()
