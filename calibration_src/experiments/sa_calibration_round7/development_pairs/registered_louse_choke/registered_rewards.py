"""Replay the final registered hit of the original Choke/Horn rooms and compare each actual drop."""
import json,gzip,sys
from . import source,original,edition
from ..registered_looter_bowl.capture import rng
from ..event_deck_selection import live
from ..bowl_doll_followups import source as collections
def run(i):
    h=source.HERE;room=source.campaign.read(h/f'ROOM_END_{i}.json');last=room['edges'][-1];a=last['action'];idx=last['step']-1
    assert last['to_page']=='COMBAT_REWARD' and a<60
    path=h/'routes'/f'{i}.json.gz';route=json.loads(gzip.decompress(path.read_bytes()))
    e,s,f=source.replay(edition,source.register()[i][0],route['actions'][:idx]);b=source.inventory(e,f)
    cfg=source.campaign.read(h/f'RETAIL_{i}.json')['inputs'];names=b['names'];inv={v:k for k,v in original.cards.REL.items()};p=b['player']
    mapped=lambda group:[[names[x[0]-1],*x[1:]] for x in group]
    cfg.update(actors=b['rows']['rows'],stats=b['cash_hp'],held=[[original.cards.paired.native_relic(inv[k]),n-1] for k,n in b['relics']],
        belt=[original.cards.paired.source.POTIONS.get(k) for k in b['belt'][:2]],piles=[mapped(g) for g in b['piles'][:3]],
        exhaust=mapped(original.cards.reader().exhaust(e._source._env)),shuffle=b['shuffle_words'],energy=int(p.get('energy',0)),block=int(p.get('block',0)),
        turn=int(p.get('turn',0))+1,powers={k.removeprefix('status_').upper():int(v) for k,v in p.items() if k.startswith('status_')},loot=rng(e),
        commands=[original.cards.command(a)])
    def prep(root,display):
        (root/'plan').write_text(json.dumps(dict(cfg,display=display)));return ['-Dr7.choke='+str(root)]
    dest=h/f'LOOT_{i}.json';file_sha=source.campaign.sha(path)
    r=source.campaign.read(dest) if dest.exists() else None
    if r is None or r['route']!=file_sha or r['peer']!=source.campaign.sha(h/'reward_peer.py'):
        r=live.run(cfg['seed'],f'choke-registered-victory-{i}',[h/'ChokeRoom.java',h/'LootRng.java'],h/'reward_peer.py',prep)
        r.pop('last',None);r.update(inputs=cfg,peer=source.campaign.sha(h/'reward_peer.py'),route=file_sha,index=i)
        source.campaign.write(dest,r)
    f=source.step(s,f,a)
    assert f.page=='COMBAT_REWARD' and not f.action_gaps
    choices=e._raw.choice_metadata['choices'];items=[];cards=[];added=False
    for m in choices:
        kind=m['kind_name'];v=int(m['parameters'][0]);up=int(m['parameters'][1])
        if kind=='GOLD':items.append(['GOLD',v])
        elif kind=='POTION':items.append(['POTION',collections.POTIONS[v]])
        elif kind=='CARD':
            cards.append([names[v-1],up])
            if not added:items.append(['CARD']);added=True
        elif kind!='SKIP':raise AssertionError((i,kind,v))
    nr=r['rows'][-2];orig=[]
    for obj in nr['rewards']:
        typ=obj['reward_type']
        orig.append([typ,obj['gold']] if typ=='GOLD' else [typ,obj['potion']['id']] if typ=='POTION' else [typ])
    print(i,items,orig,cards,r['rows'][-1]['cards'],flush=True)
    assert sorted(items)==sorted(orig) and cards==r['rows'][-1]['cards']
    from ..act_two_registered_grids.paired import fork_test
    model_inputs={str(a):fork_test(physical,e,s,f,a) for a in source.legal(f)}
    kinds=[v[0] for v in model_inputs.values()]
    assert sorted(kinds)==sorted([o[0] for o in orig]+['LEAVE']),(model_inputs,orig)
    for kind,*detail in orig:
        chosen=next(v for v in model_inputs.values() if v[0]==kind)
        if kind!='CARD':assert chosen[1:]==detail,(chosen,detail)
    model_slots={j:next(int(a) for a,v in model_inputs.items() if v[0]==obj[0]) for j,obj in enumerate(orig)}
    assert nr['hp']==f.state.vector[0] and nr['gold']==f.state.vector[2] and r['rows'][-1]['skip']
    source.campaign.write(h/f'LOOT_PAIR_{i}.json',dict(edition=edition.interface_signature().state_sha256,original=source.campaign.sha(h/f'LOOT_{i}.json'),
        floor=last['floor'] if 'floor' in last else room['floor'],step=idx+1,returned_hp=nr['hp'],wallet=nr['gold'],rewards=items,original_order=orig,raw_order_matches=orig==items,cards=cards,original_slot_to_public_action=model_slots,actual_actions=model_inputs,public=source.legal(f)))
def physical(e,s,f,a):
    before=f.state.vector;after=source.step(s,f,a);now=after.state.vector
    if after.page=='CARD_REWARD':return ['CARD']
    if after.page!='COMBAT_REWARD':return ['LEAVE']
    if now[2]>before[2]:return ['GOLD',int(now[2]-before[2])]
    got=[now[i] for i in range(17,19) if not before[i] and now[i]]
    if len(got)==1:return ['POTION',collections.POTIONS[got[0]]]
    raise AssertionError((a,after.page,after.action_gaps,before[:23],now[:23]))
if __name__=='__main__':
    for i in map(int,sys.argv[1:]) if sys.argv[1:] else source.CHOKE:run(i)
