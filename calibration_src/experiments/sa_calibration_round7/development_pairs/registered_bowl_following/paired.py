from . import capture,edition
from ..following_combat.capture import replay,legal,step
from ..bowl_doll_followups.source import POTIONS,deck

def run(i,name):
    p=capture.HERE
    original=capture.campaign.read(p/f'ORIGINAL_{i}_{name}.json')
    case=capture.campaign.read(p/f'CASE_{i}.json');gen=capture.campaign.read(p/f'GENERATE_{i}.json')
    assert original['source']==capture.campaign.sha(p/f'GENERATE_{i}.json')
    for k in ('treasure','potion','card'):
        assert list(map(int,original['generated'][k]))==gen['post'][k],(k,original['generated'][k],gen['post'][k])
    assert all(original['generated'][k]==gen['post'][k] for k in ('rarity','potion_chance'))
    e,s,f=replay(edition,case['job'],case['inputs'][:gen['index']+1])
    records=[];names=e._source._backend.CARD_IDS
    for j,row in enumerate(original['rows']):
        v=f.state.vector;b=e._raw.raw_base
        assert list(v[:4])==[row['hp'],row['max_hp'],row['gold'],row['floor']]
        assert [[names[k-1],u] for k,u in deck(b)]==[x[:2] for x in row['deck']]
        assert [POTIONS.get(n,'Potion Slot') for n in b[17:17+int(b[16])]]==[x[0] for x in row['belt']]
        item=dict(frame=j,page=f.page,assets=list(v[:4]),options=legal(f));records.append(item)
        if 'label' not in row:
            if i==1096:
                assert row['screen']=='CHEST' and row['options']==['open'] and 'proceed' in row['commands']
                assert (b[3],b[6],b[8])==(17,3,8) and f.page=='BOSS_CHEST_ROOM',(f.page,legal(f),b[3:10],v[3:10])
                assert 110 in legal(f) and 171 in legal(f),legal(f)
            else:assert row['screen']=='MAP' and int(v[6])==5
            break
        assert not f.action_gaps and f.policy_mask==f.supported_actions,(i,j,f.page,f.action_gaps,legal(f))
        assert row['screen']==f.page
        o=e._inner.delegate._reward
        options=[]
        for a,(op,slot) in sorted(o.choices.items()):
            if 110<=a<170:
                text=names[int(o.rows[slot][1])-1].lower() if op=='card' else {'open':'card','gold':'gold','potion':'potion','bowl':'bowl'}[op]
                options.append((text,a))
        if f.page=='CARD_REWARD':
            assert [[names[int(r[1])-1],r[2]] for r in o.rows if r[0]==1]==[k[:2] for k in row['cards']]
            assert [k for k,a in options]==[c[0].lower() for c in row['cards']]+['bowl'] and row['bowl'] and row['skip']
        else:assert [k for k,a in options]==row['options']
        command=row['cmd'];item['command']=command
        if command.startswith('potion use'):
            assert not row['belt'][0][1] and 70 not in legal(f) and any(r['at']==j for r in original['errors'])
            continue
        if command.startswith('choose '):a=options[int(command.split()[1])][1]
        else:a={'skip':177,'proceed':171,'potion discard 0':105}[command]
        assert a in legal(f);item['a']=a;f=step(s,f,a)
    capture.campaign.write(p/f'PAIRED_{i}_{name}.json',dict(signature=edition.interface_signature().state_sha256,
        original=capture.campaign.sha(p/f'ORIGINAL_{i}_{name}.json'),rows=records))
if __name__=='__main__':
    import sys
    for n in sys.argv[2:]:run(int(sys.argv[1]),n)
