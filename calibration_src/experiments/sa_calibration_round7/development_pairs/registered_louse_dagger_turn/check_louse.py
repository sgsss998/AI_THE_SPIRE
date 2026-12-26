"""Match each chosen target to the same original object before, during and after the discard."""
from .native import HERE,previous
from ..registered_looter_terminal.audit import RETAIL

def verify(group,obs,journal):
    t=group['slot'];amount=group['amount']
    assert t in (0,1,2) and amount==(10,0,11)[t]
    assert obs['status']=='settled' and obs['source']==RETAIL and obs['target']==t and obs['prefix']==150 and obs['source_journal']==journal
    raw=[z['game_state'] for z in obs['states']];states=group['states']
    assert [z['screen_type'] for z in raw]==['NONE','HAND_SELECT','HAND_SELECT','NONE']
    assert [z['ready'] for z in states]==[1,2,2,1]
    physical=obs['phases'];assert physical
    objects=[m['object'] for m in physical[0]['actors']]
    assert len(set(objects))==3 and all([m['object'] for m in f['actors']]==objects for f in physical)
    assert all(all(m['id']=='FuzzyLouseNormal' and m['hp']>0 for m in z['actors']) for z in physical)
    panel=[z for z in physical if z['ui']=='HAND_SELECT']
    assert panel
    for y in panel:
        target=y['actors'][t]
        assert y['card_queue']==0 and target['powers'].get('Curl Up',0)==amount
        if amount:
            queue=[v.split('/')[-2].split('.')[-1] for v in y['queue']]
            assert 'GainBlockAction' in queue and 'RemoveSpecificPowerAction' in queue
            assert queue.index('GainBlockAction')<queue.index('RemoveSpecificPowerAction')
    names=group['names']
    cards={};reverse={}
    for i,(g,sim) in enumerate(zip(raw,states,strict=True)):
        cb=g['combat_state'];native=cb['monsters']
        for j,(a,b) in enumerate(zip(native,sim['actors'],strict=True)):
            powers={p['id']:p['amount'] for p in a['powers']}
            assert a['id']=='FuzzyLouseNormal' and b['kind']=='RED_LOUSE' and j==b['slot']
            assert [a['current_hp'],a['max_hp'],a['block'],not a['is_gone']]==[b['hp'],b['maximum'],b['block'],b['alive']]
            assert powers.get('Curl Up',0)==b['curl']
        assert cb['player']['energy']==sim['energy']
        for key,grp in [('hand','hand'),('draw_pile','draw'),('discard_pile','discard')]:
            cards_native=list(cb[key]);model_cards=list(sim[grp])
            if key=='hand' and i==2:
                selected=g['screen_state']['selected'];assert len(selected)==len(sim['selected'])==1
                cards_native.insert(sim['selected'][0],selected[0])
            assert len(cards_native)==len(model_cards)
            for x,y in zip(cards_native,model_cards):
                uid=x['uuid'];idx=y[1]
                assert names[str(y[0])]==x['id'] and x['upgrades']==y[2]
                assert cards.get(uid,idx)==idx and reverse.get(idx,uid)==uid
                cards[uid]=idx;reverse[idx]=uid
        if i==3:
            picked=raw[2]['screen_state']['selected'][0]['uuid']
            assert picked in [x['uuid'] for x in cb['discard_pile']]
    return dict(slot=t,physical_object=objects[t],amount=amount,body=[z['actors'][t]['hp'] for z in states],
        block=[z['actors'][t]['block'] for z in states],visible=[z['actors'][t]['curl'] for z in states],hand_objects=len(cards),
        original_picker_frames=len(panel))
