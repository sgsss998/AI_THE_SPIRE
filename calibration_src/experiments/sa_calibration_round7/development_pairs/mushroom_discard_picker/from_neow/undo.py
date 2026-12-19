"""Retest the five selected-card decisions not covered by the passive observer on this route."""
import gzip
import json
from .plan import HERE, source, edition
from ...event_deck_selection import live
from ...combined_hand_and_sear import campaign
from ...following_combat.capture import replay, step, legal


def run():
    folder=HERE/'bound_grid'
    journal=[json.loads(row) for row in gzip.open(folder/'ELITE_NATURAL_ACTIONS.jsonl.gz','rt')]
    captures={r['data']['capture_id']:r['data']['post'] for r in map(json.loads,gzip.open(folder/'ELITE_NATURAL_native.jsonl.gz','rt')) if r['kind']=='native_capture'}
    plan=source.campaign.read(folder/'PLAN.json')
    menu=source.campaign.read(folder/'MENU_CHECKED.json')
    inputs=[r['index'] for r in menu['open'] if r['screen']=='HAND_SELECT']
    assert inputs==[62,114,124,173,240]
    cases=[]
    for index in inputs:
        raw=journal[index]['before']['raw']
        observation=captures[raw['capture_alignment']['capture_id']]
        rule=observation['independent_legal_actions']
        assert rule['unknown_domains']==['unchoose'] and rule['reasons']==['selected_card_update_rule_not_reviewed']
        assert rule['boundary']['admissible'] and observation['selection']['num_to_select']==1
        prior=journal[index-1]['before']['raw']['game_state']['screen_state']
        now=raw['game_state']['screen_state']
        assert not prior['selected'] and len(now['selected'])==1 and not now['can_pick_zero']
        chosen=now['selected'][0]
        hand=[{k:c[k] for k in ('id','uuid','cost','upgrades')} for c in prior['hand']]
        slot=next(i for i,c in enumerate(hand) if c['uuid']==chosen['uuid'])
        cases.append(dict(index=index,hand=hand,slot=slot,packet=journal[index]['before']['raw_hash']))

    def prepare(root,display):
        (root/'cards').write_text(json.dumps(cases));(root/'seed').write_text(display)
        return ['-Dspire.r7.mushroom.undo='+str(root)]
    peer=HERE.parents[1]/'angry_deaths/peer.py'
    result=live.run(plan['seed'],'mushroom-selected-undo',[HERE/'SelectedDiscard.java'],peer,prepare)
    return compare(plan,menu,cases,result)


def compare(plan,menu,cases,result):
    folder=HERE/'bound_grid'
    paired=[]
    with campaign.geometry.for_runtime(edition),campaign.geometry.using(edition.interface_signature()):
        for case,actual in zip(cases,result['trials'],strict=True):
            index=case['index'];cards=[c['uuid'] for c in case['hand']]
            pos=case['slot'];remaining=cards[:pos]+cards[pos+1:];selected=[cards[pos]]
            assert actual==dict(index=index,target=case['hand'][pos]['id'],hand_before_undo=remaining,selected_before_undo=selected,
              hand_after_undo=remaining+selected,selected_after_undo=[],hand_after_reselect=remaining,selected_after_reselect=selected)
            e,s,f=replay(edition,plan['job'],[r['action'] for r in plan['rows'][:index]])
            order=e._raw.hand_order
            assert order.selected==(pos,) and list(order.remaining)==[j for j in range(len(cards)) if j!=pos],(index,pos,order)
            assert 179 in legal(f) and not f.action_gaps
            f=step(s,f,179);order=e._raw.hand_order
            assert [cards[j] for j in order.remaining]==actual['hand_after_undo'] and order.selected==()
            a=110+len(cards)-1;assert a in legal(f)
            f=step(s,f,a);order=e._raw.hand_order
            assert [cards[j] for j in order.selected]==actual['selected_after_reselect'] and [cards[j] for j in order.remaining]==actual['hand_after_reselect']
            paired.append(dict(index=index,packet=case['packet'],card=case['hand'][pos],undo=179,reselect=a,
                               remaining_uuid=remaining,selected_uuid=selected[0]))
    source.campaign.write(folder/'MENU_UNDO.json',dict(signature=plan['signature'],native_receipt=result,source_hand_cases=cases,paired=paired,
        audited_menus=menu['counts'],equal_after_targeted_branches=menu['counts']['menus_equal']+len(paired),
        map_return_only=len(menu['open'])-len(paired),scope='Controlled retail re-creation of the five recorded physical hands, followed by the native select, undo and reselect handlers. Full original route remains untouched.'))
    print(len(paired),'original undo/reselect branches confirmed',flush=True)


if __name__=='__main__':run()
