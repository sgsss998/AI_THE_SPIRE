"""Compare full original options, physical card identity and inventories at each of the two reward rooms."""
from . import edition
from .source import HERE,source,at,campaign,step
from .original import CASES
from ...background_native.offscreen_probe import RETAIL
from ...event_results.session import deck,relics
from ...shop_range.audit import REL
from ...wall.verify import legal
from ..elite_modifiers.paired_orders import POTIONS,REWARDS
from ..discovery_mechanics.compare_bowl import norm


def compare(e,s,f,receipt):
    assert receipt['source']==RETAIL and receipt['fixture_sources']['FixedBowlOffer.java']==campaign.sha(HERE/'FixedBowlOffer.java')
    n=0;counts=dict(card=0,bowl=0,back=0,discard=0,gold=0,leave=0,blocked_drink=0)
    keep=[];names=e._source._backend.CARD_IDS;reported={r['at']:r['error'] for r in receipt['errors']}
    for i,row in enumerate(receipt['rows']):
        v=f.state.vector
        assert list(v[:4])==[row['hp'],row['max_hp'],row['gold'],row['floor']]
        assert [[names[k-1],up] for k,up in deck(v)]==[card[:2] for card in row['deck']]
        assert [(norm(REL[k]),c-1) for k,c in relics(v)]==[(norm(k),c) for k,c in row['relics']]
        assert [POTIONS[k] if k else 'Potion Slot' for k in v[17:17+int(v[16])]]==[p[0] for p in row['belt']]
        if row['screen']=='MAP':
            # The controlled native room was attached to its test map node. No route was selected here.
            assert v[6]==5 and i==len(receipt['rows'])-1;continue
        assert f.page==row['screen'] and not f.action_gaps and f.policy_mask==f.supported_actions
        actions=legal(f);view=[];card_faces=[];physical_golds=[]
        for a in actions:
            if not 110<=a<170:continue
            off=322+6*(a-110);kind,ref,up=v[off:off+3]
            if kind==1:
                name=names[int(ref)-1];view.append(norm(name)+'+'*int(up));card_faces.append([name,int(up)])
            else:
                view.append(REWARDS.get(kind,'gold' if kind==4 else 'unknown'))
                if kind==4:physical_golds.append(int(ref))
        assert card_faces==[card[:2] for card in row['cards']] and view==[norm(k.rstrip('+'))+'+'*(len(k)-len(k.rstrip('+'))) for k in row['options']]
        assert [[70+j in actions,105+j in actions] for j in range(int(v[16]))]==[p[1:] for p in row['belt']]
        expected={110+j for j in range(len(view))}|{105+j for j,p in enumerate(row['belt']) if p[2]}
        if row['screen']=='CARD_REWARD':
            assert row['bowl'] and row['skip'] and 'skip' in row['commands']
            expected.add(177)
        else:
            assert 'proceed' in row['commands'];expected.add(171)
            assert physical_golds==[x['gold'] for x in row['rewards'] if x['reward_type']=='GOLD']
        assert sorted(expected)==actions
        keep.append(dict(page=f.page,actions=actions,wallet_health=list(v[:3]),menu=row['options'],belt=row['belt']))
        label=row.get('label')
        if label is None:continue
        after=receipt['rows'][i+1]
        if label=='try-drink':
            assert reported[i]=='Selected potion cannot be used.' and 70 not in expected
            assert all(after[k]==row[k] for k in ('screen','hp','max_hp','gold','deck','belt','commands','options','cards','rewards','bowl','skip'))
            counts['blocked_drink']+=1
            continue
        if label.startswith('take'):
            j=int(label[4:]);assert row['cards'][j][2] and after['deck']==row['deck']+[row['cards'][j]]
            counts['card']+=1
        elif label=='bowl':
            assert after['hp']==row['hp']+2 and after['max_hp']==row['max_hp']+2 and after['deck']==row['deck']
            counts['bowl']+=1
        elif label=='back':
            assert after['deck']==row['deck'] and after['screen']=='COMBAT_REWARD' and 'card' in after['options']
            counts['back']+=1
        elif label in ('discard','gold','leave'):counts[label]+=1
        if label=='discard':assert after['belt']==[['Potion Slot',False,False],*row['belt'][1:]] and after['deck']==row['deck']
        if label=='gold':assert after['gold']==row['gold']+physical_golds[0]
        a=177 if label=='back' else 171 if label=='leave' else 105 if label=='discard' else 110+int(row['cmd'].split()[1])
        f=step(s,f,a);n+=1
    return dict(native=receipt['fixture_sources'],checked=keep,states=len(receipt['rows']),counts=counts,accepted_inputs=n)


def one(floor,label):
    case,_,_=source()
    original=campaign.read(HERE/f'F{floor}_{label}.json')
    row=next(r for r in case['partial_menus'] if r['floor']==floor)
    assert original['physical_packet']==row['physical']['packet']
    return compare(*at(edition,row['index']),original)

def run():
    case,g,job=source();target={r['index']:r for r in case['partial_menus']}
    e,s,f=at(edition,0);fixed=[]
    for i,a in enumerate(g['actions']):
        if i in target:
            old=target[i]
            assert not f.action_gaps and f.policy_mask==f.supported_actions and f.page==old['screen'] and legal(f)==old['legal']
            assert e._raw.packet_sha256==old['physical']['packet']
            fixed.append(dict(index=i,old=old['reasons'],now=f.action_gaps,legal=legal(f),packet=e._raw.packet_sha256,page=f.page))
        f=step(s,f,a)
    assert len(fixed)==6 and f.done and f.state.vector[0]==0
    paths={};counts={}
    for floor in (4,5):
        for name in CASES:
            r=one(floor,name);paths[f'{floor}/{name}']=r
            for op,val in r['counts'].items():counts[op]=counts.get(op,0)+val
    result=dict(edition=edition.interface_signature().state_sha256,retail=RETAIL,seed=g['seed'],job=job,
        original_actions=len(g['actions']),terminal_stats=list(f.state.vector[:6]),six=fixed,paths=paths,original_states=sum(x['states'] for x in paths.values()),
        operations=counts,source=campaign.sha(HERE/'source.py'))
    campaign.write(HERE/'RESULT.json',result);print('VERIFIED',len(fixed),len(paths),result['original_states'],counts,result['edition'],flush=True)
if __name__=='__main__':run()
