"""Compare both menus, actual target, belt, resources, independent potion RNG and remaining offers."""
import argparse
import gzip
import json
from pathlib import Path
from experiments.common_relic193.pools import core_pools
from ..following_combat.capture import replay,step,legal
from ..registered_wheel_removal.source import current
from ...shop_range.followup import effects
from .source import HERE,OLD,campaign,loot
from . import candidate

def offered(f,e):
    v=f.state.vector
    names=e._source._backend.CARD_IDS
    rows=[v[j:j+6] for j in range(322,706,6) if v[j] and not v[j+4]]
    if f.page=='CARD_REWARD':
        return [[names[int(r[1])-1],int(r[2])] for r in rows if r[0]==1]
    items=[]
    for tag,val,ref,group,_,_ in rows:
        val=int(val)
        if tag==15:items.append(['CARD',None])
        elif tag==3:items.append(['POTION',loot.POTIONS[val]])
        elif tag==4:items.append(['GOLD',val])
        elif tag==2:items.append(['RELIC',core_pools()[0][loot.REL[val]]])
        elif tag==5:items.append(['SAPPHIRE_KEY',core_pools()[0][loot.REL[int(ref)]]])
        else:raise ValueError(f'Unverified reward kind {tag}')
    return items

def compare(record):
    doc=campaign.files.read(record)
    i=doc['index'];src=HERE/'cases'/f'{i:04}.json';case=campaign.files.read(src)
    from experiments.ordinary_reward_hooks193.audit import RETAIL
    assert doc['status']=='settled' and doc['source']==RETAIL and doc['input_sha']==campaign.files.sha(src)
    filepath=next((OLD/'cohort'/case['sig']).glob(f'*/routes/{i:04}.json.gz'))
    assert campaign.files.sha(filepath)==case['route']
    with gzip.open(filepath,'rt') as stream: route=json.load(stream)
    e,s,f=replay(candidate,case['job'],route['row']['actions'][:case['step']])
    assert e._raw.packet_sha256==case['raw']
    rows=[]
    for j,r in enumerate(doc['rows']):
        x=current(e,f);v=f.state.vector
        assert f.page==r['page'] and v[:4]==(r['hp'],r['max_hp'],r['gold'],r['floor']),(i,j,r['page'],f.page)
        assert [list(z[:2]) for z in x['master']]==r['deck'] and x['held']==r['relics'] and list(x['keys'])==r['keys'],(i,j,'assets')
        assert x['belt']==[None if p=='Potion Slot' else p for p,_,_ in r['belt']]
        words=effects.reader().streams(e._source._env)[0]
        assert [int(w) for w in words]==r['words'],(i,j,'rng',list(words),r['words'])
        if f.page=='CARD_REWARD':
            want=r['cards']
            rights=set(range(110,110+len(want)+int(bool(r['bowl'])))) | ({177} if r['skip'] else set())
        else:
            want=[]
            for item in r['rewards']:
                k=item['reward_type']
                value={'CARD':None,'GOLD':item.get('gold'),'POTION':item.get('potion',{}).get('id'),
                       'SAPPHIRE_KEY':item.get('link',{}).get('id'),'RELIC':item.get('relic',{}).get('id')}[k]
                want.append([k,value])
            rights=set(range(110,110+len(want))) | ({171} if 'proceed' in r['commands'] else set())
        assert offered(f,e)==want,(i,j,'offers',offered(f,e),want)
        for slot,(_,usable,drop) in enumerate(r['belt']):
            if usable:rights.add(70+slot)
            if drop:rights.add(105+slot)
        assert rights==set(legal(f)) and f.policy_mask==f.supported_actions and not f.action_gaps,(i,j,'mask',rights,legal(f),f.action_gaps)
        assert not candidate.checks.audit_frame(f)
        rows.append(dict(page=f.page,mask=sorted(rights),words=list(words),hp=r['hp'],max_hp=r['max_hp'],belt=x['belt']))
        if 'sent' in r:
            cmd=r['sent'].split()
            if cmd[0]=='choose':a=110+int(cmd[1])
            else:a=(70 if cmd[1]=='use' else 105)+int(cmd[2])
            before=f;f=step(s,f,a)
            assert not candidate.checks.audit_transition(before,a,f),(i,j,'transition')
            rows[-1]['action']=a
    out=dict(signature=candidate.interface_signature().state_sha256,index=i,branch=doc['branch'],
             registered=case['route'],original=campaign.files.sha(record),states=rows)
    campaign.files.write(HERE/f"PAIRED_{i}_{doc['branch']}.json",out)
    print(i,doc['branch'],len(rows),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('records',nargs='+',type=Path)
    for record in p.parse_args().records:compare(record)
