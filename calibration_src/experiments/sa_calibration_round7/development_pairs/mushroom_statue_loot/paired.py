"""Read the game and model separately and compare all reward rows, controls and received entities."""
from . import edition,original,source
from ..bowl_doll_followups import paired as comparison

def run(label):
    plan=original.PLANS[label];path=source.HERE/('ORIGINAL_'+label+'.json')
    data=source.campaign.read(path);case=source.campaign.read(source.CASE)
    assert data['status']=='settled' and data['source']==source.RETAIL and data['seed']==case['job']['seed']
    assert data['case']==source.campaign.sha(source.CASE) and data['physical_start']==case['packet']
    assert data['peer']==source.campaign.sha(source.HERE/'peer.py') and data['fixture_sources']['MushroomFight.java']==source.campaign.sha(source.HERE/'MushroomFight.java')
    assert data['plan']==plan and data['source_capture']==source.campaign.sha(source.HERE/'SOURCE.json')
    generated=data['generated'];expected=source.campaign.read(source.HERE/'SOURCE.json')['after']
    for key,v in expected.items():
        physical=list(map(int,generated[key])) if isinstance(v,list) else generated[key]
        assert physical==v,(key,physical,v)
    assert [x.get('options') for x in data['event'][:2]]==[['stomp','eat'],['fight']]
    assert data['event'][2]['enemies']==['FungiBeast']*3
    e,s,f=source.replay(edition,case['job'],case['actions']);errors={r['at']:r['error'] for r in data['errors']}
    assert set(errors)=={i for i,cmd in enumerate(plan) if cmd.startswith('try')}
    log=[]
    for i,retail in enumerate(data['rows']):
        action=retail.get('label');public=comparison.model(e,f)
        native=comparison.retail(retail)
        # The only key reading belongs to the original freshly generated reward screen.
        # No key is a choice in these branches, compare the measured reading once.
        if i:native.pop('keys',None)
        try:comparison.compare(public,native)
        except ValueError as exc:raise ValueError((label,i,action,*exc.args)) from exc
        if i:
            prior=data['rows'][i-1]
            old=prior['deck']
            assert retail['deck'][:len(old)]==old
            chosen=plan[i-1].startswith('take')
            assert len(retail['deck'])==len(old)+int(chosen)
            if chosen:
                idx=int(prior['cmd'].split()[1])
                assert retail['deck'][-1]==prior['cards'][idx],(label,i,'original card entity did not match choice')
        a=None
        if action is not None:
            assert action==plan[i]
            cmd=retail['cmd'].split()
            if cmd[0]=='choose':a=public['controls'][int(cmd[1])]
            elif cmd[0]=='proceed':a=171
            elif cmd[0]=='skip':a=177
            elif cmd[:2]==['potion','discard']:a=105+int(cmd[2])
            elif cmd[:2]==['potion','use']:
                assert 'cannot be used' in errors[i].lower() and 70+int(cmd[2]) not in source.legal(f),(label,i,errors[i])
            else:raise ValueError(cmd)
        if a is not None:
            old=f;f=source.step(s,f,a)
            assert not edition.checks.audit_frame(f) and not edition.checks.audit_transition(old,a,f)
        log.append(dict(name=action,public_id=a,matched_fields=list(native),state=public))
    assert len(log)==len(plan)+1 and log[-1]['state']['screen']=='MAP'
    result=dict(branch=label,source=source.campaign.sha(path),frames=log,rejected=len(errors))
    print(label,len(log),'states,',len(errors),'original refusals',flush=True)
    return result

def main(labels):
    result=[run(label) for label in labels]
    if set(labels)==set(original.PLANS):
        source.campaign.write(source.HERE/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,branches=result,
            states=sum(len(r['frames']) for r in result),confirmed_inputs=sum(len(r['frames'])-1-r['rejected'] for r in result),
            refusals=sum(r['rejected'] for r in result)))
if __name__=='__main__':
    import sys
    main(sys.argv[1:] or list(original.PLANS))
