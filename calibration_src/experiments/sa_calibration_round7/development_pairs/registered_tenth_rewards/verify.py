from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import RETAIL,dump
from . import capture,retail,edition,final_escape_retail


def rules():
    selected={}
    for group,methods in dump(('monsters.exordium.Looter','monsters.city.Mugger')).items():
        death=methods['die()V'];turn=methods['takeTurn()V']
        assert any('stolenGold:I' in line for line in death) and sum('addStolenGoldToRewards' in line for line in death)==1
        assert any('EscapeAction.<init>' in l for l in turn) and not any('addStolenGoldToRewards' in l for l in turn)
        selected[group]=dict(death=[line for line in death if 'stolenGold' in line or 'addStolenGoldToRewards' in line],
            escape=[line for line in turn if 'EscapeAction.<init>' in line],death_sha256=sha256('\n'.join(death).encode()).hexdigest())
    return selected


def run():
    p=capture.HERE;io=capture.io;c=io.read(p/'CASE.json');receipt=[];sim=[]
    assert c['step']==412 and c['purse_source'][3]==[40,40]
    expected={**retail.BRANCHES,'poisoned':(1,None,['returned','ordinary','leave'])}
    for name,(victim,amounts,labels) in expected.items():
        source=p/('ORIGINAL_'+name+'.json');r=io.read(source);rows=r['rows'];start,end=rows[0],rows[-1];actors=r['generated']['actors'];amounts=amounts or [40,40]
        assert r['original_jar']==RETAIL and r['source']==io.sha(p/'CASE.json')
        code,driver=(final_escape_retail.source,final_escape_retail.peer) if name=='poisoned' else (retail.source,retail.peer)
        assert (r['java'],r['peer'])==tuple(sha256(func().encode()).hexdigest() for func in (code,driver))
        assert (r['victim'],r['pockets'],r['plan'])==(victim,amounts,labels) and r['status']=='settled'
        assert [a['pocket'] for a in actors]==amounts and [a['id'] for a in actors]==['Looter','Mugger']
        assert actors[victim]['dead'] and actors[victim]['hp']==0 and actors[1-victim]['escaping'] and not actors[1-victim]['dead']
        assert [b['cmd'] for b in r['event']]==[f'play 1 {victim}','end'] and r['generated']['act']==2
        if name=='poisoned':
            source_actor=r['event'][-1]['enemies'][0];assert source_actor[:5]==['Looter',13,47,6,'ESCAPE']
            assert dict(source_actor[5])['Poison']==1 and dict(source_actor[5])['Strength']==1 and actors[0]['hp']==12
            assert [a['hp'] for a in actors]==[a['hp'] for a in c['after_actors']]
        gold=amounts[victim]
        assert start['rewards']==[dict(gold=gold,reward_type='STOLEN_GOLD'),dict(gold=19,reward_type='GOLD'),dict(reward_type='CARD')]
        assert end['gold']-start['gold']==(0 if name=='pass' else gold+19) and end['screen']=='MAP'
        assert [end[k]-start[k] for k in ('hp','max_hp')]==[2*int(name=='bowl')]*2
        if name=='card':
            choice=next(r for r in rows if r['screen']=='CARD_REWARD')['cards'];assert [c[:2] for c in choice]==[['Footwork',1]]
            assert end['deck'][:-1]==start['deck'] and end['deck'][-1][:2]==choice[0][:2] and end['deck'][-1][2] not in {c[2] for c in start['deck']}
        else:assert end['deck']==start['deck']
        assert start['belt']==[['GamblersBrew',False,True],['Potion Slot',False,False]]
        assert end['belt']==([['Potion Slot',False,False]]*2 if 'drop0' in labels else start['belt'])
        assert len(r['errors'])==int('try0' in labels);out=r['generated']
        for k in ('treasure','potion','card'):assert list(map(int,out[k]))==c['post'][k]
        assert all(out[k]==c['post'][k] for k in ('rarity','potion_chance'))
        receipt.append(dict(branch=name,source=io.sha(source),states=len(rows),stolen=gold,ordinary=19,final_gold=end['gold']))
        if name in ('bowl','card','pass','poisoned'):
            pair=io.read(p/('PAIRED_'+name+'.json'))
            assert pair['original']==io.sha(source) and pair['signature']==edition.interface_signature().state_sha256
            assert len(pair['rows'])==len(rows);sim.append([name,len(rows)])
    asymmetric=io.read(p/'ASYMMETRIC_PAIRED.json')
    assert asymmetric['signature']==edition.interface_signature().state_sha256 and asymmetric['actual_observed_pockets']==[60,20]
    assert asymmetric['original']==io.sha(p/'ORIGINAL_asymmetric_mugger.json') and len(asymmetric['rows'])==4
    assert asymmetric['rows'][-1]['resources'][2]==192
    sim.append(['asymmetric_mugger',len(asymmetric['rows'])])
    nat=io.read(p/'NATURAL.json');neg=io.read(p/'NEGATIVE.json')
    assert nat['signature']==neg['signature']==edition.interface_signature().state_sha256 and nat['archive']==io.sha(p/'ROUTE.json.gz')
    assert (nat['actions'],nat['floor'],nat['outcome'],nat['gaps'],nat['first_partial'])==(506,28,'loss',0,None)
    assert len(set(neg['rejected']))==16
    data=dict(signature=nat['signature'],parent=c['parent'],original_jar=RETAIL,original_branches=receipt,
        paired=sim,negative=neg['rejected'],original_rules=rules(),registered=nat)
    io.write(p/'VERIFIED.json',data)
    return data


if __name__=='__main__':run()
