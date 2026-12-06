"""Keep unaltered inputs, reconstruct the living actors' boolean powers, and count every other difference."""
import gzip,json
from .paired import HERE,campaign
def canonical(powers):
    values=dict(powers)
    if 'intangibleplayer' in values:values['intangible']=values.pop('intangibleplayer')
    if 'wraithformv2' in values:values['wraithform']=-values.pop('wraithformv2')
    return {key:(1 if key in ('surrounded','backattack') and value==-1 else value) for key,value in values.items()}
def verify(input_name):
    file=HERE/input_name;doc=campaign.read(file);out=[]
    for case in doc['results']:
        raw=HERE/(case['case']+'-retail.json.gz')
        assert campaign.sha(raw)==case['receipt']
        with gzip.open(raw,'rt') as fd:receipt=json.load(fd)
        animation=[];unresolved=[];tested=0;available=0
        for state,row in zip(case['states'],receipt['rows']):
            raw_game=row['snapshot']['game_state'];combat=raw_game.get('combat_state');index=row['index']
            assert state['index']==index
            if row['command']!='@wait' and row['command'] is not None:available+=1
            for key,test in state['checks'].items():
                tested+=1
                if test['ok']:continue
                o,m=test['original'],test['model']
                if key.startswith('powers '):
                    slot=int(key.split()[1]);actor=combat['monsters'][slot]
                    if actor['current_hp']==0 and actor['is_gone']:
                        animation.append(dict(at=index,slot=slot,original=o,model=m))
                        continue
                    if actor['id'] in ('SpireShield','SpireSpear') and all(x['current_hp']>0 for x in combat['monsters']) and state['facing'] in (1,2):
                        m=dict(m)
                        if slot+1!=state['facing']:m['backattack']=1
                    if canonical(o)==m:continue
                if key=='player powers' and canonical(o)==m:continue
                unresolved.append(dict(at=index,field=key,original=o,model=m))
        if len(case['states'])!=len(receipt['rows']):unresolved.append(dict(missing_original_states=len(receipt['rows'])-len(case['states'])))
        out.append(dict(scenario=case['case'],original_stop=receipt['reason'],actions=available,frames=len(case['states']),checks=tested,unresolved=unresolved,dead_animation=animation))
    return out
def run():
    out=verify('PROFILE.json')
    assert not any(x['unresolved'] for x in out)
    clock=next(x for x in out if x['scenario']=='shield-clock')
    raw=json.load(gzip.open(HERE/'shield-clock-retail.json.gz','rt'))['rows']
    before=next(x for x in raw if x['command']=='@wait');after=raw[before['index']+1]
    first,last=(x['snapshot']['game_state']['combat_state'] for x in (before,after))
    assert first['monsters'][0]['powers'] and not last['monsters'][0]['powers'] and first['player']==last['player']
    assert first['monsters'][1]==last['monsters'][1]
    return campaign.write(HERE/'VERIFIED.json',dict(profile='BaseMod fixes enabled, plus live observable last-elite controls',source_sha=campaign.sha(HERE/'PROFILE.json'),results=out))
if __name__=='__main__':run()
