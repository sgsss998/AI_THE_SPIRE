"""Check the two original death paths separately through public Gym decisions and native object identities."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from ..registered_louse_strike_clock import paired as louse
from ..registered_round23_corpse_clock import paired as shared
from . import edition as ed
files=shared.files;HERE=ed.HERE
action=ed.louse.bind(shared.action,edition=ed)
state=ed.louse.bind(shared.compare_state,POWER=dict(shared.POWER,Strength='STRENGTH',Shackled='SHACKLED'))
mapping=ed.controls(SimpleNamespace(original_action=lambda *v:(None,None),model_to_original=lambda *v:None,
                                    inspect=lambda *v:{'unmatched_model_actions':[222,223]}))
def check(gym,doc,key):
    val=doc['states'][key];tick=doc['updates'][val['frame']-1]
    state(gym,val,tick)
    assert not ed.checks.audit_frame(gym.frame)
    return val,tick

def run_branch(mode,gym,report):
    doc=shared.read(HERE/f'ORIGINAL_{mode}.json.gz');ticks=doc['updates'];states=doc['states'];notes=[];timeline={}
    receipt=ed.receipt_parent(shared.prior_receipts)
    for ix in range(141,198):
        row=report['rows'][ix-1];a=row['public_action'];key=f'before_{ix}'
        if key in states:
            r=states[key];tick=ticks[r['frame']-1];m=getattr(gym.frame,'strike_clock',None)
            if m and m.phase=='after_card' and not tick['actors'][0]['powers']:
                now=gym.frame;note=action(gym,223);notes.append(receipt.note(now,223,note,len(notes),ed.geometry))
            check(gym,doc,key)
        if ix==142:
            staged=dict(aid=a,command=row['command'],before={'raw':states['before_142']['raw']},after={'raw':states['before_143']['raw']})
            mapping.original_action(staged,gym.frame,gym.engine)
        if ix==143:
            cast=states['before_142']['raw']['game_state']['combat_state']['hand'][0]['uuid'];body=tick['actors'][0]
            assert tick['actors'][1]['dead'] and tick['actors'][1]['id']=='SpikeSlime_L' and not body['dead'] and body['powers']=={'Weakened':2}
            native=states['before_143']['raw']['game_state']['combat_state']
            assert cast==native['discard_pile'][-1]['uuid']
            if mode=='split':
                stop=states['elapsed_143']['frame'];start=r['frame'];changes=[];initial=ticks[start-1]
                for u in ticks[start-1:stop]:
                    for attr in ('ui','hp','block','turn','energy','gold','powers','hand','discard','draw','exhaust','ai','card','shuffle','misc','hp_rng','current','queue','card_queue'):
                        assert u[attr]==initial[attr]
                    assert u['actors'][1:]==initial['actors'][1:]
                    m=u['actors'][0];assert m['object']==body['object'] and m['hp']==0 and m['powers']==({} if m['dead'] else {'Weakened':2})
                    flying=any(z['uuid']==cast and z['destination']=='DISCARD_PILE' for z in u['flights'])
                    phase='flight' if flying else 'faded' if m['dead'] else 'landed'
                    if not changes or changes[-1][1]!=phase:changes.append((u['frame'],phase))
                assert [phase for _,phase in changes]==['flight','landed','faded']
                timeline['medium_wait']=changes
                for label,expected in [('before_143','wait 20'),('landing_143','wait 120')]:
                    p,t=check(gym,doc,label);f=gym.frame;e=gym.engine;req=dict(aid=223,before={'raw':p['raw']},command=expected)
                    assert mapping.model_to_original(223,req,f,e)==expected
                    ida,ev=mapping.original_action(req,f,e);assert ida==223 and ev['card_uuid']==cast and ev['slot']==0
                    wrong=deepcopy(req);wrong['before']['raw']['game_state']['combat_state']['discard_pile'][-1]['uuid']='other'
                    assert mapping.model_to_original(223,wrong,f,e) is None
                    assert mapping.inspect(f,e,req)['unmatched_model_actions']==[222]
                    after=action(gym,223);notes.append(receipt.note(f,223,after,len(notes),ed.geometry))
                check(gym,doc,'elapsed_143')
                assert not gym.action_masks()[223]
        if ix==196:
            assert len(gym.frame.expired_fields)==3 and not gym.frame.strike_clock and not gym.action_masks()[223]
            past=states['before_195']['frame'];now=states['before_196']['frame']
            first=ticks[past-1];last=ticks[now-1]
            l=first['actors'][1];lastbody=last['actors'][1]
            assert l['hp']==4 and l['powers']=={'Poison':4,'Shackled':8,'Strength':-8}
            assert lastbody['object']==l['object'] and lastbody['hp']==0 and lastbody['dead'] and not lastbody['powers']
            assert last['actors'][3]['hp']==first['actors'][3]['hp'] and not last['actors'][3]['powers']
            flip=[];prev=None
            for u in ticks[past-1:now]:
                m=u['actors'][1]
                s=(m['hp'],m['dying'],m['dead'],m['powers'])
                if s!=prev:flip.append((u['frame'],s));prev=s
            assert any(s[0]==0 and s[1] and not s[2] for _,s in flip) and any(s[2] and not s[3] for _,s in flip)
            timeline['poison_death']=flip
            if mode=='split':
                check(gym,doc,'landing_196');check(gym,doc,'elapsed_196')
                assert not gym.action_masks()[223]
        if a is not None:action(gym,a)
    check(gym,doc,'terminal');assert not gym.frame.done
    if notes:
        shape=ed.geometry.describe(ed.interface_signature())
        receipt.verify_extra(dict(model_interface=dict(version=shape.version,actions=224,observation=3657),actions=[223]*len(notes),extended_actions=notes),shape,lambda *_:None)
    return dict(source=files.sha(HERE/f'ORIGINAL_{mode}.json.gz'),prefix=197,frames=len(ticks),notes=notes,events=timeline)

def run():
    report=shared.read(ed.louse.HERE/'originals/27.json.gz');gym=ed.SilentA20(process_master='slime-oracle-gym');gym.reset(seed=report['seed'])
    for row in report['rows'][:140]:
        if row['public_action'] is not None:action(gym,row['public_action'])
    with ed.geometry.for_runtime(ed),ed.geometry.using(ed.interface_signature()):
        result={mode:shared.fork_test(run_branch,mode,gym,report) for mode in ('immediate','split')}
    files.write(HERE/'PAIRED.json',dict(signature=ed.interface_signature().state_sha256,branches=result))
    print([(k,v['frames'],len(v['notes'])) for k,v in result.items()])
if __name__=='__main__':run()
