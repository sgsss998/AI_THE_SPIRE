"""Recheck every retained retail button and persistent resource on the registered reward."""
import gzip
import json
from pathlib import Path
from . import candidate, original
from ..bowl_doll_followups import paired
from ..following_combat.capture import replay, step, legal

HERE = Path(__file__).resolve().parent
digest = original.digest

def model(e,frame):
    vector=frame.state.vector
    ids=e._source._backend.CARD_IDS
    buttons=legal(frame)
    out=dict(screen='MAP' if vector[6]==5 else frame.page,
        stats=list(map(int,vector[:4])),keys=list(map(bool,vector[12:15])),
        deck=[[ids[k-1],u] for k,u in paired.source.deck(vector)],
        held=[[paired.native_relic(i),n-1] for i,n in paired.source.relics(vector)],
        slots=[paired.source.POTIONS.get(int(w),'Potion Slot') for w in vector[17:17+int(vector[16])]])
    if out['screen']=='MAP':
        return out
    assert not frame.action_gaps and frame.policy_mask==frame.supported_actions
    out['belt_legal']=[[70+i in buttons,105+i in buttons] for i in range(len(out['slots']))]
    opts=[];rewards=[];cards=[];aids=[]
    for aid in (a for a in buttons if 110<=a<170):
        index=322+6*(aid-110)
        kind,wire,upgrade,_,flags,on=map(int,vector[index:index+6])
        assert flags==0 and on
        if kind==1:
            name=ids[wire-1];cards.append([name,upgrade]);label=paired.norm(name)+'+'*upgrade
        elif kind==14:
            label='bowl'
        else:
            label={2:'relic',3:'potion',4:'gold',5:'emerald_key',15:'card'}[kind]
            value=paired.native_relic(wire) if kind==2 else paired.source.POTIONS[wire] if kind==3 else wire if kind==4 else None
            rewards.append([label,value])
        opts.append(label);aids.append(aid)
    out.update(options=opts,cards=cards,rewards=rewards,controls=aids,proceed=171 in buttons,back=177 in buttons,bowl='bowl' in opts)
    accounted=aids+[a for a in (171,177) if a in buttons]
    for i,(use,drop) in enumerate(out['belt_legal']):
        if use:accounted.append(70+i)
        if drop:accounted.append(105+i)
    assert set(buttons)==set(accounted)
    return out

def run(label,module=candidate):
    case=json.loads((HERE/'CASE_419.json').read_bytes())
    path=HERE/f'ORIGINAL_{label}.json.gz'
    record=json.load(gzip.open(path))
    assert (record['status'],record['case'],record['source'],record['peer'],record['fixture'])==(
        'settled',digest(HERE/'CASE_419.json'),original.RETAIL,digest(HERE/'peer.py'),digest(HERE/'Fixture.java'))
    assert record['plan']==original.PLANS[label] and not record['errors']
    e,s,f=replay(module,case['job'],case['inputs'][:176])
    log=[]
    for i,row in enumerate(record['rows']):
        observed=paired.retail(row);actual=model(e,f)
        try:paired.compare(actual,observed)
        except ValueError as error:raise AssertionError((label,i,error.args)) from error
        if i:
            prev=record['rows'][i-1]
            old=prev['deck']
            assert row['deck'][:len(old)]==old
            if prev['label'].startswith('take'):
                assert row['deck'][len(old):]==[prev['cards'][int(prev['cmd'].split()[-1])]]
            else:assert len(row['deck'])==len(old)
        command=row.get('cmd','').split()
        aid=None
        if command:
            assert row['label']==record['plan'][i]
            if command[0]=='choose':aid=actual['controls'][int(command[1])]
            elif command[0]=='skip':aid=177
            elif command[0]=='proceed':aid=171
            else:raise ValueError(command)
            prior=f;f=step(s,f,aid)
            assert not module.checks.audit_frame(f) and not module.checks.audit_transition(prior,aid,f)
        log.append(dict(label=row.get('label'),aid=aid,fields=list(observed),options=observed.get('options'),stats=observed['stats']))
    assert len(log)==len(record['plan'])+1
    return dict(record=digest(path),states=log)
if __name__=='__main__':
    results={label:run(label) for label in original.PLANS}
    from ... import campaign
    campaign.write(HERE/'PAIRED.json',dict(version=candidate.interface_signature().state_sha256,source=original.RETAIL,
        branches=results,states=sum(len(v['states']) for v in results.values()),note='Controlled reward position. Map arrival and persistent items checked; path choices on the fixture map are outside this comparison.'))
