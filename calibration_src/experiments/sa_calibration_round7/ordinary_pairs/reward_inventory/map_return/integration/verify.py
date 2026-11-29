"""Run prior development controls from V76 process registrations; do not draw seeds."""
from dataclasses import replace
from hashlib import sha256
from types import SimpleNamespace
import json
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies as bind
from .....selection_inventory.smoke_clock import paired as escape, native
from ... import context
from . import batch,compare,edition,geometry,runner

write=context.campaign.write
read=context.campaign.read
ZERO=(0,)*6
old=edition.parent

def registered():
    file=context.campaign.HERE/'regression'/old.interface_signature().state_sha256/'process-manifest.json'
    return read(file)['jobs']


def check_prefix(f,g):
    assert len(f.state.vector)==3439 and len(g.state.vector)==3445
    assert f.state.vector==g.state.vector[:-6] and g.state.vector[-6:]==ZERO
    assert f.state.vector[3430:3439]==g.state.vector[3430:3439]
    return list(g.state.vector[3430:3439])


def smoke():
    first=read(context.campaign.RUNS/batch.SOURCE/'manifest.json')['jobs'][0]['process_rng']
    native_file=escape.HERE/'ORIGINAL_CLOCK_WITH_NATIVE.json'
    original=read(native_file)
    clock=[x for x in original['clock_readings'] if x['kind'] in ('before_command','after_command') and x['command'].startswith('potion use')]
    a,b,c,d=clock;gap=c['frame']-b['frame']
    expected=[native.remaining(x['float_bits'],x['escaping']) for x in clock]
    assert expected==[0,151,147,147] and gap==4
    def at(module):
        configured=SimpleNamespace(make_engine=lambda:module.make_engine(process_words=first['initial_words'],purchase_sound=first['shop_pitch']),make_session=module.make_session)
        return bind(escape.initial,candidate=SimpleNamespace(wrap=lambda _:configured))(None)[1:]
    before,f=at(old);owner,g=at(edition)
    records=[]
    def track(label):
        process=check_prefix(f,g)
        assert any(process) and compare.smoke_frame(g).state.vector==f.state.vector[:-9]
        assert context.legal(f)==context.legal(g)
        records.append(dict(frame=label,ticks=g.state.vector[3429],process=process,belt=g.state.vector[17:19],hp=g.state.vector[:2]))
    track('original seed 15 after the 60-input prefix and controlled belt replacement')
    for action in (71,70,223):
        prior=g
        if action==223:
            real=original['potion']
            receipt=dict(command='potion use 1',before=real[0]['raw'],after=real[1]['raw'])
            timing=dict(before=dict(float_bits=d['float_bits'],is_escaping=True),after=dict(float_bits=0,is_escaping=False))
            witness=compare.natural_wait(real[-2]['raw'],real[-1]['raw'],g,smoke_receipt=receipt,clock=timing)
            assert witness and witness['original_inputs']==0 and witness['action']==223
            assert compare.natural_wait(real[-2]['raw'],real[-1]['raw'],g,smoke_receipt=receipt,clock=timing,intervening_commands=['end']) is None
        def act(s,f):
            kw={'elapsed_ticks':gap} if action==70 else {}
            return s.step(action,frame_id=f.frame_id,action_version=f.action_version,**kw)
        f=act(before,f);g=act(owner,g);track(action)
        if action==223:
            with geometry.using(edition.interface_signature()):note=runner.note(prior,action,g,3)
            assert (note['ticks'],note['next_ticks'])==(147,0)
    assert [r['ticks'] for r in records]==[0,151,147,0] and g.page=='COMBAT_REWARD' and g.state.vector[:2]==(39,71)
    return dict(seed=15,source_sha256=context.campaign.sha(native_file),registered_process=first,frames=records,wait=witness,receipt=note)


def bottle_name(code):
    if not code:return 'Potion Slot'
    return next(p['id'] for p in context.effects.POOL if p['wire']==code)


def cauldron():
    route=next(x for x in context.routes() if x['seed']==4000025)
    reg=next(j for j in registered() if j['seed']==route['seed'])
    route=dict(route,process=reg)
    _,a,f=context.at(route,old,0);e,b,g=context.at(route,edition,0)
    frame_count=0;empty_count=0
    for action in [None]+route['actions']:
        if action is not None:f=context.step(a,f,action);g=context.step(b,g,action)
        check_prefix(f,g);frame_count+=1
        empty_count+=not any(g.state.vector[17:19])
    original_file=context.HERE/'CAULDRON_ORIGINAL.json'
    raw=read(original_file)['receipts'][-6:]
    ids={x['id']:x['wire'] for x in context.effects.POOL}
    branches=[];maps=[]
    for first in (True,False):
        engine,owner,frame=context.at(route,edition)
        for action in ((71,105) if first else (71,105,110,105)):
            frame=context.step(owner,frame,action)
        frame=context.step(owner,frame,171)
        v=frame.state.vector
        assert not any(v[17:19]) and any(v[3430:3439]) and v[3429]==0
        expected=(1,14,20,18,0,0) if first else (1,20,18,0,0,0)
        assert v[-6:]==expected and context.legal(frame)==[110,176]
        maps.append((v,context.legal(frame)))
    left,right=maps
    assert left[0][:-6]==right[0][:-6] and left[1]==right[1] and left[0]!=right[0]
    for row,action in zip(raw,[71,105,171,176,110,None],strict=True):
        v=g.state.vector
        assert [bottle_name(x) for x in v[17:19]]==[x[0] for x in row['belt']]
        assert list(v[:4])==[row[k] for k in ('hp','max','gold','floor')]
        assert (v[6]==5)==(row['screen']=='MAP')
        actual=[v[n+1] for n in range(322,706,6) if v[n]==3]
        assert actual==[ids[x['potion']['id']] for x in row['items']]
        assert not g.action_gaps and not edition.checks.audit_frame(g)
        branches.append(dict(command=row.get('sent'),action=action,v76_process=v[3430:3439],new_six=v[-6:],reward_ids=actual,belt=v[17:19],legal=context.legal(g)))
        if action is not None:
            after=context.step(b,g,action)
            assert not edition.checks.audit_transition(g,action,after)
            g=after
    g=context.step(b,g,171);g=context.step(b,g,110)
    assert g.state.vector[3]==3 and g.state.vector[-6:]==ZERO
    digest=lambda v:sha256(json.dumps(v,separators=(',',':')).encode()).hexdigest()
    return dict(seed=4000025,process=reg,original_source_sha256=context.campaign.sha(original_file),
                equal_default_prefix_frames=frame_count,empty_belt_default_frames=empty_count,original_steps=branches,
                collision=[dict(v76_prefix_sha256=digest(v[:-6]),new_sha256=digest(v),extra_six=v[-6:]) for v,_ in maps],
                next_floor=g.state.vector[3],next_floor_memory=g.state.vector[-6:])


def run():
    before=geometry.base.describe(old.interface_signature());after=geometry.describe(edition.interface_signature())
    assert geometry.base.smoke_offset(before)==geometry.smoke_offset(after)==3429 and before.extra_at==after.extra_at==3323
    wrong=replace(edition.interface_signature(),observation_dimension=3439)
    try:geometry.describe(wrong)
    except ValueError:pass
    else:raise AssertionError('Wrong dimensions accepted')
    result=dict(parent_signature=old.interface_signature().metadata(),signature=edition.interface_signature().metadata(),
                seven_first=after.extra_at,clock=3429,process=list(range(3430,3439)),map=list(range(3439,3445)),smoke=smoke(),cauldron=cauldron())
    write(batch.HERE/'COMPATIBILITY.json',result)
    print(result['signature']['state_sha256'],result['cauldron']['equal_default_prefix_frames'],flush=True)
if __name__=='__main__':run()
