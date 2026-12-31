"""Verify the true Horn callback and timing on each actor, matched decisions and complete policy reruns."""
from pathlib import Path
from copy import deepcopy
from . import candidate,natural,survey,horn
from ..original_predator_power import audit as predator
H=survey.HERE
def check_queue(source,with_horn=True):
    if source['status']!='settled':return False
    data=source['horn']
    if not with_horn:return data==[]
    if len(data)!=2:return False
    a,b=data;extra=['RelicAboveCreatureAction','GainEnergyAction','DrawCardAction']
    return (a['phase']=='before' and b['phase']=='after' and a['hp']==0 and a['slot']==b['slot']
            and a['enemy']==b['enemy'] and a['energy']==b['energy'] and a['hand']==b['hand'] and a['draw']==b['draw']
            and b['queue']==a['queue']+extra)
def run():
    sig=candidate.interface_signature().state_sha256
    n=survey.campaign.read(H/'NATURAL.json');assert n['signature']==sig and len(n['cases'])==7
    assert all(r['actions']>r['old'] and r['semantic'] is None and (r['first_partial'] is None or r['first_partial']['step']>r['old']) for r in n['cases'])
    docs={};evidence={};decisions=[];powers=[];controls={};timers=[]
    for p in sorted(H.glob('ORIGINAL_*.json')):
        x=survey.campaign.read(p);i=x['index'];mode=x['control'];docs[i,mode]=x
        assert check_queue(x,mode not in ('nonlethal','horn_off')) and x['case']==survey.campaign.sha(H/f'CASE_{i}.json')
        if mode=='nonlethal':
            target=(next(c for c in survey.campaign.read(H/'SOURCE_52.json')['cases'] if c['index']==i)['action']-10)//10
            assert len(x['rows'])==2 and x['rows'][1]['actors'][target]['current_hp']>0 and any(k[0]=='Gremlin Horn' for k in x['rows'][0]['held'])
        if mode=='fade':
            frames=x['rows'][-1]['fade_updates'];idx=next(j for j,r in enumerate(frames) if r['dead'])
            a,b=frames[idx-1],frames[idx]
            assert a['corpse'] and not b['corpse'] and a['timer']>=0>b['timer'] and any(not z['queue'] and not z['card_queue'] and not z['has_action'] for z in frames)
            same={k for k in a if a[k]==b[k]};assert set(('screen','energy','hp','block','turn','hand','others'))<=same
            timers.append(dict(index=i,before=a['tick'],after=b['tick'],powers=a['corpse'],queue_before=a['queue'],queue_after=b['queue'],timer_after=b['timer']))
        evidence[p.name]=survey.campaign.sha(p)
    for p in sorted((H/'paired'/sig).glob('*.json')):
        x=survey.campaign.read(p);z=docs[x['index'],x['mode']]
        assert x['original']==evidence[f"ORIGINAL_{x['index']}_{x['mode']}.json"] and all(not f['differences'] for f in x['states'])
        for frame in x['states']:
            if frame['raw_corpse_powers']:powers.append(dict(index=x['index'],mode=x['mode'],step=frame['step'],raw=frame['raw_corpse_powers']))
        decisions.append(dict(index=x['index'],mode=x['mode'],states=len(x['states'])));evidence[str(p.relative_to(H))]=survey.campaign.sha(p)
    assert {i for i,m in docs if m=='nonlethal'}=={5103,5524}
    for i in (2651,5524,5886):
        with_,without=(docs[i,m]['rows'][-1] for m in ('present','horn_off'))
        assert with_['player']['energy']==without['player']['energy']+1 and len(with_['witness']['hand'])==len(without['witness']['hand'])+1
        assert [m['current_hp'] for m in with_['actors']]==[m['current_hp'] for m in without['actors']]
        controls[str(i)]=dict(energy_delta=1,hand_delta=1,same_enemy_hp=True)
    assert len(decisions)==14 and sum(z['states'] for z in decisions)==35 and len(timers)==3
    negative={}
    for mark in ('changed_order','extra_draw','paid_early','wrong_actor'):
        y=deepcopy(docs[5103,'present'])
        if mark=='changed_order':y['horn'][1]['queue'][-2:]=y['horn'][1]['queue'][-2:][::-1]
        elif mark=='extra_draw':y['horn'][1]['queue'].append('DrawCardAction')
        elif mark=='paid_early':y['horn'][1]['energy']+=1
        else:y['horn'][1]['slot']+=1
        negative[mark]=not check_queue(y)
    reference=survey.campaign.read(H/'CASE_5103.json')['after']['rows']
    for key in ('queue','card_queue','turn_ended','end_queued','has_specimen'):
        negative[key]=not horn.ordinary(dict(reference,**{key:1}))
    for key in ('escaping','will_escape','half_dead'):
        bad=deepcopy(reference);bad['rows'][1][key]=True;negative[key]=not horn.ordinary(bad)
    bad=deepcopy(reference);bad['physical_order'].insert(1,-1);negative['replaced_roster']=not horn.ordinary(bad)
    assert all(negative.values())
    for f in ('SOURCE_52.json','NATURAL.json','candidate.py','control.cpp','session.py','horn.py','survey.py','capture.py','original.py','Moves.java','Frames.java','HornWatch.java','paired.py','probe.py','natural.py','audit.py','reconcile.py'):
        evidence[f]=survey.campaign.sha(H/f)
    for p in (H/'routes'/sig).glob('*.gz'):evidence[str(p.relative_to(H))]=survey.campaign.sha(p)
    survey.campaign.write(H/'FILES.json',dict(signature=sig,files=evidence))
    survey.campaign.write(H/'AUDIT.json',dict(signature=sig,source=survey.campaign.sha(H/'FILES.json'),native_runs=len(docs),native_decisions=decisions,
          queues_without_horn=controls,negative=negative,fade=timers,corpse_powers=powers,natural=n['cases'],split_roster_control=2651))
    print(sig,len(docs),len(decisions),len(negative),timers)
if __name__=='__main__':run()
