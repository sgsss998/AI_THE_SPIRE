"""Compare the playable shop menu, the entire public shelf and original purchase results."""
from . import edition,original,source
from experiments.common_relic193.pools import core_pools
from experiments.ordinary_reward_hooks193.audit import RETAIL
from ..forge_with_ornithopter import source as stock_source

NAMES=core_pools()[0]
def spelling(s):return ''.join(c for c in s.lower() if c.isalnum())

def model(e,f):
    v=f.state.vector;ids=e._source._backend.CARD_IDS;mask=source.legal(f)
    held=[[NAMES[source.REL[k]],(-1 if v[2772] else -2) if source.REL[k]=='MAW_BANK' else int(count)-1] for k,count in source.relics(v)]
    model=dict(page=f.page,gold=int(v[2]),hp=[int(v[0]),int(v[1])],bank=bool(v[2772]),held=held,
        belt=[[source.POTIONS.get(v[17+j],'Potion Slot'),70+j in mask,105+j in mask] for j in range(int(v[16]))],
        deck=[[ids[k-1],int(up)] for k,up in source.deck(v)],shelf=[],choices=[],leave=178 in mask,proceed=171 in mask)
    if f.page=='SHOP_ROOM':
        if 110 in mask:model['choices']=['shop']
        return model
    assert f.page=='SHOP_SCREEN'
    for k in range(322,706,6):
        typ,val,up,price,flags,enabled=map(int,v[k:k+6])
        if not typ:continue
        name=ids[val-1] if typ==1 else NAMES[source.REL[val]] if typ==2 else source.POTIONS[val] if typ==3 else 'purge'
        if 110+(k-322)//6 in mask:model['choices'].append(spelling(name))
        model['shelf'].append((typ,spelling(name),up if typ==1 else 0,price))
    model['shelf'].sort()
    return model

def retail(r):
    out=dict(page=r['page'],gold=r['gold'],hp=[r['hp'],r['max_hp']],bank=r['physical']['bank_active'],held=r['relics'],
        belt=r['belt'],deck=[c[:2] for c in r['deck']],shelf=[],choices=[spelling(s) for s in r['choices']],
        leave='leave' in r['commands'],proceed='proceed' in r['commands'])
    if r['page']=='SHOP_SCREEN':
        shop=r['shop']
        for typ,field in ((1,'cards'),(2,'relics'),(3,'potions')):
            out['shelf'] += [(typ,spelling(i['id']),i.get('upgrades',0),i['price']) for i in shop[field]]
        if shop['purge_available']:out['shelf'].append((11,'purge',0,shop['purge_cost']))
        out['shelf'].sort()
    return out

def run(label):
    path=source.HERE/('ORIGINAL_'+label+'.json');record=source.campaign.read(path)
    assert record['source']==RETAIL and record['seed']==source.inputs()[0]['seed'] and record['status']=='settled'
    assert record['peer_sha256']==source.campaign.sha(source.HERE/'peer.py')
    assert record['fixture_sources']['ShardShop.java']==source.campaign.sha(source.HERE/'ShardShop.java')
    pos=source.campaign.read(source.HERE/'POSITION.json')['after'];errors={r['at']:r['message'] for r in record['errors']}
    e,s,f=source.at(edition,143);rows=[]
    for i,r in enumerate(record['rows']):
        x=model(e,f);native=retail(r);aid=None
        assert not f.action_gaps and f.policy_mask==f.supported_actions
        for field,expected in native.items():
            if field=='shelf' and f.page=='SHOP_ROOM':continue
            if x[field]!=expected:raise AssertionError((label,i,field,x[field],expected))
        # The merchant builds its inventory upon room entry, before the first click.
        if i==0:
            for key in ('card','merchant','potion','relic','bias'):assert r['physical'][key]==pos[key],key
        assert r['physical']['prism']==bool(r['physical']['max_orbs']) and r['physical']['max_orbs'] in (0,1)
        assert bool(r['physical']['max_orbs'])==any(g[0]=='PrismaticShard' for g in x['held'])
        if i:
            prior=record['rows'][i-1];old_deck=prior['deck']
            assert r['deck'][:len(old_deck)]==old_deck
            if prior['label']=='backstab':
                face=next(c for c in prior['shop']['cards'] if c['id']=='Backstab')
                assert r['deck'][-1]==[face['id'],face['upgrades'],face['uuid']]
        label_i=r.get('label');cmd=r.get('cmd','').split()
        if cmd:
            if cmd[0]=='choose':aid=110+int(cmd[1])
            elif cmd[0]=='leave':aid=178
            elif cmd[:2]==['potion','discard']:aid=105+int(cmd[2])
            elif cmd[:2]==['potion','use']:
                assert i in errors and 'cannot be used' in errors[i].lower() and 70+int(cmd[2]) not in source.legal(f)
            else:raise ValueError(cmd)
        if aid is not None:
            old=f;f=source.step(s,f,aid)
            assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(old,aid,f)
        rows.append(dict(label=label_i,game=r.get('cmd'),action=aid,model=x,orb_slots=r['physical']['max_orbs']))
    print(label,len(rows),len(errors),flush=True)
    return dict(name=label,original=source.campaign.sha(path),states=rows,refused=len(errors))

def main(labels):
    values=[run(label) for label in labels]
    if set(labels)==set(original.PLANS):
        source.campaign.write(source.HERE/'PAIRS.json',dict(signature=edition.interface_signature().state_sha256,branches=values,
            states=sum(len(r['states']) for r in values),accepted=sum(len(r['states'])-1-r['refused'] for r in values),refused=sum(r['refused'] for r in values)))
if __name__=='__main__':
    import sys
    main(sys.argv[1:] or list(original.PLANS))
