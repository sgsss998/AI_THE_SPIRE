"""Check the only two hand menus during the surviving turn, including revoking the selected Slimed."""
import json
import gzip
from .plan import HERE,source,campaign,edition,replay,step,legal
from ...event_deck_selection import live


def run():
    c=source.campaign;p=c.read(HERE/'PLAN.json')
    journal=[json.loads(row) for row in gzip.open(HERE/'ELITE_NATURAL_ACTIONS.jsonl.gz','rt')]
    native={r['data']['capture_id']:r['data']['post'] for r in map(json.loads,gzip.open(HERE/'ELITE_NATURAL_native.jsonl.gz','rt')) if r['kind']=='native_capture'}
    before,chosen=[journal[i]['before']['raw'] for i in (316,317)]
    first,last=[native[r['capture_alignment']['capture_id']]['independent_legal_actions'] for r in (before,chosen)]
    assert first['status']=='complete' and last['unknown_domains']==['unchoose']
    cards=[{k:row[k] for k in ('id','uuid','upgrades','cost')} for row in before['game_state']['screen_state']['hand']]
    sel=chosen['game_state']['screen_state']['selected'];assert len(sel)==1
    slot=next(i for i,r in enumerate(cards) if r['uuid']==sel[0]['uuid'])
    assert slot==1 and cards[slot]['id']=='Slimed'
    spec=dict(index=317,hand=cards,slot=slot)
    def prepare(root,display):
        (root/'cards').write_text(json.dumps([spec]));(root/'seed').write_text(display)
        return ['-Dspire.r7.mushroom.undo='+str(root)]
    proof=live.run(p['seed'],'slime-target-selected',[HERE.parent/'from_neow/SelectedDiscard.java'],
                   HERE.parents[1]/'angry_deaths/peer.py',prepare)
    [actual]=proof['trials'];ids=[x['uuid'] for x in cards];other=ids[:slot]+ids[slot+1:];key=[ids[slot]]
    assert actual==dict(index=317,target='Slimed',hand_before_undo=other,hand_after_undo=other+key,hand_after_reselect=other,
                        selected_before_undo=key,selected_after_undo=[],selected_after_reselect=key)
    log=[]
    with campaign.geometry.for_runtime(edition),campaign.geometry.using(edition.interface_signature()):
        e,s,f=replay(edition,p['job'],[r['action'] for r in p['rows'][:316]])
        for i,rule,raw in ((316,first,before),(317,last,chosen)):
            expected=[]
            for a in rule['semantic_actions']:
                if a['type']=='confirm':expected.append(172)
                else:
                    assert a['type']=='choose'
                    physical=raw['game_state']['screen_state']['hand'][a['choice_index']]
                    assert (a['object_id'],a['object_uuid'])==(physical['id'],physical['uuid'])
                    expected.append(110+a['choice_index'])
            if i==317:expected.append(179)
            assert sorted(expected)==legal(f)
            log.append(dict(after_actions=i,menu=legal(f),current=p['rows'][i]['action']))
            if i==316:f=step(s,f,p['rows'][i]['action'])
        f=step(s,f,179);order=e._raw.hand_order
        assert not order.selected and [ids[j] for j in order.remaining]==other+key
        f=step(s,f,114);order=e._raw.hand_order
        assert [ids[j] for j in order.selected]==key and [ids[j] for j in order.remaining]==other
    c.write(HERE/'HAND.json',dict(signature=p['signature'],source=c.sha(HERE/'ELITE_NATURAL.json'),states=log,branch=proof,receipt=spec))
    print(log)


if __name__=='__main__':run()
