"""Exercise the natural kill, pure waits, immediate Defend and the independently replayed other target."""
from copy import deepcopy
from types import SimpleNamespace
from silent_env.runtime import StaleFrameError
from ..registered_round23_corpse_clock import paired as reference
from . import edition as ed

HERE=ed.HERE
files=reference.files
action=ed.bind(reference.action,edition=ed)
original=ed.controls(SimpleNamespace(original_action=lambda *a:(None,None),model_to_original=lambda *a:None,
                                    inspect=lambda *a:{'unmatched_model_actions':[222,223]}))

def sample(gym,doc,label):
    state=doc['states'][label]
    tick=doc['updates'][state['frame']-1]
    reference.compare_state(gym,state,tick)
    return state,tick

def timeline(doc):
    start=doc['states']['before_14']['frame']
    stop=doc['states']['elapsed_14']['frame']
    ticks=doc['updates'][start-1:stop]
    cast=doc['states']['before_13']['raw']['game_state']['combat_state']['hand'][1]['uuid']
    one=ticks[0]
    keys=('ui','turn','hp','block','energy','gold','powers','hand','discard','draw','exhaust','selected','ai','card','shuffle','misc','hp_rng','current','queue','card_queue')
    changes=[]
    for t in ticks:
        assert all(t[k]==one[k] for k in keys)
        body,live=t['actors']
        assert live==one['actors'][1] and live['powers']=={'Curl Up':11}
        assert all(body[k]==one['actors'][0][k] for k in ('id','object','maximum','hp','block','dying','intent','gone'))
        assert body['hp']==0 and body['dying'] and body['gone']
        assert body['powers']==({} if body['dead'] else {'Weakened':1})
        pending=any(f['uuid']==cast and f['destination']=='DISCARD_PILE' for f in t['flights'])
        phase='flight' if pending else 'faded' if body['dead'] else 'landed'
        if not changes or changes[-1][1]!=phase:changes.append((t['frame'],phase))
    assert [p for _,p in changes]==['flight','landed','faded']
    assert changes[1][0]<=doc['states']['landing_14']['frame']<changes[2][0]
    return changes

def check_clock(gym,doc,label,command,notes):
    r,w=sample(gym,doc,label)
    e=gym.engine;f=gym.frame;row=dict(before={'raw':r['raw']},aid=223,command=command)
    assert f.strike_clock and original.model_to_original(223,row,f,e)==command
    a,n=original.original_action(row,f,e)
    assert a==223 and n['slot']==0 and n['stacks']==1 and n['power']=='Weakened'
    assert original.inspect(f,e,row)['unmatched_model_actions']==[222]
    for bad in ('uuid','power','species'):
        other=deepcopy(row);c=other['before']['raw']['game_state']['combat_state']
        if bad=='uuid':c['discard_pile'][-1]['uuid']='wrong-instance'
        elif bad=='power':c['monsters'][0]['powers'][0]['amount']=3
        else:c['monsters'][0]['id']='SpikeSlime_M'
        assert original.model_to_original(223,other,f,e) is None
        assert original.inspect(f,e,other)['unmatched_model_actions']==[222,223]
    assert n['card_uuid']==doc['states']['before_13']['raw']['game_state']['combat_state']['hand'][1]['uuid']
    physical=reference.horn.backend(e._source._env)
    before=(reference.horn.moves(physical),reference.horn.cards(physical))
    now=action(gym,223)
    assert before==(reference.horn.moves(physical),reference.horn.cards(physical))
    notes.append(ed.receipt_parent(reference.prior_receipts).note(f,223,now,len(notes),ed.geometry))
    try:gym.session.step(223,frame_id=f.frame_id,action_version=f.action_version)
    except StaleFrameError:pass
    else:raise AssertionError('Expired wait accepted')

def branch(mode,gym,report):
    doc=reference.read(HERE/f'ORIGINAL_{mode}.json.gz')
    r,t=sample(gym,doc,'before_13')
    assert not gym.frame.strike_clock and not gym.action_masks()[223]
    after='control_after' if mode=='other' else 'before_14';a=21 if mode=='other' else 11
    row=dict(before={'raw':r['raw']},after={'raw':doc['states'][after]['raw']},aid=a,command='play 2 1' if mode=='other' else 'play 2 0')
    original.original_action(row,gym.frame,gym.engine);action(gym,a)
    _,w=sample(gym,doc,after);notes=[];ticks=[]
    if mode=='other':
        assert not gym.frame.strike_clock and not gym.action_masks()[223]
        assert [(m['hp'],m['block'],m['powers']) for m in w['actors']]==[(4,0,{'Weakened':1}),(9,11,{})]
    else:
        assert gym.frame.strike_clock.phase=='flight' and gym.frame.strike_clock.slot==0
        if mode=='split':
            ticks=timeline(doc)
            for label,cmd in (('before_14','wait 20'),('landing_14','wait 120')):
                check_clock(gym,doc,label,cmd,notes)
            sample(gym,doc,'elapsed_14')
            assert not gym.action_masks()[223] and gym.frame.strike_clock.phase=='faded'
            shape=ed.geometry.describe(ed.interface_signature())
            ed.receipt_parent(reference.prior_receipts).verify_extra(dict(model_interface=dict(version=shape.version,actions=224,observation=3657),
                          actions=[223,223],extended_actions=notes),shape,lambda *_:None)
        action(gym,0);_,following=sample(gym,doc,'before_15')
        if mode=='immediate':
            assert gym.frame.strike_clock.phase=='after_card' and following['actors'][0]['powers']=={'Weakened':1} and gym.action_masks()[223]
        action(gym,170);sample(gym,doc,'terminal')
        assert not gym.frame.done and not gym.frame.strike_clock
    return dict(original=files.sha(HERE/f'ORIGINAL_{mode}.json.gz'),original_prefix=doc['prefix'],observed_updates=len(doc['updates']),clock_transitions=ticks,
                public_wait_receipts=notes,original_target=0 if mode!='other' else 1)

def run():
    report=reference.read(HERE/'originals/27.json.gz')
    g=ed.SilentA20(process_master='louse-original-27');g.reset(seed=report['seed'])
    for r in report['rows'][:12]:action(g,r['public_action'])
    with ed.geometry.for_runtime(ed),ed.geometry.using(ed.interface_signature()):
        result={k:reference.fork_test(branch,k,g,report) for k in ('immediate','split','other')}
    files.write(HERE/'PAIRED.json',dict(signature=ed.interface_signature().state_sha256,branches=result))
    print([(k,r['observed_updates'],len(r['public_wait_receipts'])) for k,r in result.items()])
if __name__=='__main__':run()
