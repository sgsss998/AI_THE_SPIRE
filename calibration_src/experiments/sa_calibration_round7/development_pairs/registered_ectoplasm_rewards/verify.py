from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from . import capture,original,edition


def run():
    p=capture.HERE;io=capture.io;c=io.read(p/'CASE.json');branches=[]
    for name,plan in original.PATHS.items():
        src=p/('ORIGINAL_'+name+'.json');r=io.read(src);rows=r['rows'];start,end=rows[0],rows[-1]
        assert r['native_jar']==RETAIL and r['source']==io.sha(p/'CASE.json') and r['plan']==plan
        assert r['java']==sha256(original.java().encode()).hexdigest() and r['peer']==sha256(original.peer().encode()).hexdigest()
        gen=r['generated']
        assert gen['enemy_hp']==0 and gen['act']==2 and r['event'][0]['cmd']=='play 1 0' and r['event'][0]['enemies']==[gen['actor']]
        for k in ('treasure','potion','card'):assert list(map(int,gen[k]))==c['post'][k],(name,k)
        assert all(gen[k]==c['post'][k] for k in ('rarity','potion_chance'))
        assert start['options']==['gold','potion','card'] and start['gold']==8 and start['rewards'][0]==dict(reward_type='GOLD',gold=18)
        assert start['rewards'][1]['potion']['id']=='Energy Potion' and end['screen']=='MAP'
        assert end['gold']==(26 if name=='without_ectoplasm' else 8) and len(r['errors'])==plan.count('try0')
        assert all(err['error']=='Selected potion cannot be used.' for err in r['errors'])
        for j,q in enumerate(rows):
            if q.get('label')=='ordinary':
                assert rows[j+1]['gold']==(26 if name=='without_ectoplasm' else 8) and 'gold' not in rows[j+1]['options']
            if q['screen']=='CARD_REWARD':
                assert [u[:2] for u in q['cards']]==[['Deadly Poison',0],['Finisher',1],['Quick Slash',0]] and q['bowl'] and q['skip']
        assert all(end[k]-start[k]==2*int(name=='bowl') for k in ('hp','max_hp'))
        chosen={'deadly':0,'finisher':1,'slash':2}.get(name)
        if chosen is None:assert start['deck']==end['deck']
        else:
            cards=next(q['cards'] for q in rows if q['screen']=='CARD_REWARD')
            assert end['deck'][:-1]==start['deck'] and end['deck'][-1][:2]==cards[chosen][:2]
            assert end['deck'][-1][2] not in {u[2] for u in start['deck']}
        assert [q[0] for q in end['belt']]==(['Energy Potion','Potion Slot'] if name=='deadly' else ['Potion Slot']*2)
        if name!='without_ectoplasm':
            paired=io.read(p/('PAIRED_'+name+'.json'))
            assert paired['signature']==edition.interface_signature().state_sha256 and paired['original']==io.sha(src) and len(paired['states'])==len(rows)
        branches.append(dict(name=name,states=len(rows),attempted_drinks=len(r['errors']),final_hp=end['hp'],final_max=end['max_hp'],final_gold=end['gold'],original=io.sha(src)))
    neg=io.read(p/'NEGATIVE.json');nat=io.read(p/'NATURAL.json');sig=edition.interface_signature().state_sha256
    assert nat['signature']==neg['signature']==sig and nat['archive']==io.sha(p/'ROUTE.json.gz') and nat['input']==io.sha(p/'CASE.json')
    assert (nat['steps'],nat['floor'],nat['reason'],nat['gaps'],nat['first_partial'])==(444,20,'loss',0,None) and len(set(neg['rejected']))==12
    refs={'characters.AbstractPlayer':('gainGold(I)V','Ectoplasm'),'rewards.RewardItem':('claimReward()Z','AbstractPlayer.gainGold'),
          'potions.EnergyPotion':('use(Lcom/megacrit/cardcrawl/core/AbstractCreature;)V','GainEnergyAction')}
    classes=dump(tuple(refs));rules={}
    for cls,(fn,term) in refs.items():
        lines=classes[cls][fn];selected=[l for l in lines if term in l];assert selected
        rules[cls]=dict(method=fn,matching=selected,sha256=sha256('\n'.join(lines).encode()).hexdigest())
    data=dict(signature=sig,parent=c['parent'],original_game=RETAIL,branches=branches,rules=rules,negative=neg['rejected'],natural=nat)
    io.write(p/'VERIFIED.json',data)
    return data
if __name__=='__main__':run()
