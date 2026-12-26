from dataclasses import replace
from . import source,edition,session
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch

def resized(f,updates):
    v=list(f.state.vector)
    for slot,value in updates.items():v[slot]=value
    return replace(f,state=replace(f.state,vector=tuple(v)))

def run(i):
    e,s,f=source.opening(i,edition);a=source.case(i)['actions'][-1];raw=e._raw;label=session.BEGGAR if i!=3064 else session.CLERIC
    assert session.origin(e,f,a)==(label,4)
    checked=[]
    invalid={'wrong option':(f,111 if i!=3064 else 110),'unaffordable quote':(resized(f,{2:74}),a),
             'wrong act':(resized(f,{4:3}),a),'unknown event':(resized(f,{9:999}),a),
             'past screen':(replace(f,engine_steps=f.engine_steps-1),a),'boolean action':(f,True)}
    for reason,(bad,aid) in invalid.items():
        assert session.origin(e,bad,aid) is None,reason;checked.append(reason)
    paid=source.step(s,f,a)
    assert session.payment(e,f,paid,label,None)
    for reason,k in [('free removal',2),('changed max hp',1),('changed gold price',2),('gold-belt substitution',17),('new relic counter',33),('different deck entity',706)]:
        value=f.state.vector[k] if reason=='free removal' else paid.state.vector[k]+1
        assert not session.payment(e,f,resized(paid,{k:value}),label,None),reason;checked.append(reason)
    grid=source.step(s,paid,110) if i!=3064 else paid
    selected=source.step(s,grid,110);preview=selected.frame_id
    for reason,number,frame,version,error in [('expired offer',110,grid.frame_id,selected.action_version,StaleFrameError),
            ('wrong action space',172,preview,'wrong',InterfaceMismatch),('second row without undo',111,preview,selected.action_version,UnverifiedSemanticsError)]:
        try:s.step(number,frame_id=frame,action_version=version)
        except error:checked.append(reason)
        else:raise AssertionError(reason)
    undone=source.step(s,selected,173);assert undone.state.vector==grid.state.vector
    assert set(int(undone.state.vector[2684+j])-203 for j in range(len(session.physical.current_deck(e))-1))==set(range(1,int(undone.state.vector[22])))
    for reason,number in [('escape before choosing',173),('confirm before choosing',172),('past physical deck',110+int(undone.state.vector[22])-1)]:
        try:s.step(number,frame_id=undone.frame_id,action_version=undone.action_version)
        except UnverifiedSemanticsError:checked.append(reason)
        else:raise AssertionError(reason)
    assert e._raw.raw_base[2]==f.state.vector[2]-75
    source.campaign.write(source.HERE/f'NEGATIVE_{i}.json',dict(signature=edition.interface_signature().state_sha256,checks=checked));print(i,len(checked),flush=True)

if __name__=='__main__':
    for i in source.CASES:run(i)
