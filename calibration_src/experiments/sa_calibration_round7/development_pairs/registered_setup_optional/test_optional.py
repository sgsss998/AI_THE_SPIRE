"""Exercise invalid operations and identity/target guards on the actual archived combats."""
from dataclasses import replace
from . import source,edition,session,unload
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.actions import IllegalGameAction

def rejected(session,frame,action,stale=False):
    try:
        session.step(action,frame_id=frame.frame_id,action_version=frame.action_version)
    except (StaleFrameError,UnverifiedSemanticsError,IllegalGameAction,ValueError) as exc:
        if stale:assert isinstance(exc,StaleFrameError) or 'stale' in str(exc).lower()
        return type(exc).__name__
    raise AssertionError('Unexpected acceptance: '+str(action))

def run():
    records=[]
    for i in source.CASES:
        job,row,seq=source.case(i);e,s,f=source.replay(edition,job,seq)
        menu=source.legal(f)
        assert not f.done and not f.action_gaps and list(menu)==list(range(110,110+len(menu)))
        no_select=rejected(s,f,172);target=rejected(s,f,10)
        old=f;f=source.step(s,f,110)
        stale=rejected(s,old,110,True)
        if i!=1504:
            assert 172 in source.legal(f) and 179 in source.legal(f)
            f=source.step(s,f,179);assert 172 not in source.legal(f)
        records.append(dict(index=i,body=menu,empty_confirm=no_select,no_enemy_target=target,stale=stale))
    job,_,actions=source.case(1504);e,s,f=source.replay(edition,job,actions[:-3]);v=f.state.vector
    assert unload.targets(v,20) and not unload.targets(v,10) and not unload.targets(v,170)
    row=993+52
    t=list(v);t[row+1]=30
    assert not unload.targets(t,20)
    t=list(v);t[row+unload.base.CURL]=0;assert not unload.targets(t,20)
    f=source.step(s,f,20);m=session.battle.r3.ordinary.observer().inspect(e._source._env)['rows']
    assert [(x['hp'],x['block']) for x in m]==[(16,0),(0,0)]
    f=source.step(s,f,10);m=session.battle.r3.ordinary.observer().inspect(e._source._env)['rows']
    assert [(x['hp'],x['block']) for x in m]==[(11,9),(0,0)]
    f=source.step(s,f,70)
    assert session.liquid_board(e,replace(f,engine_steps=f.engine_steps+1),2) is None
    assert session.liquid_board(e,f,1) is None
    source.campaign.write(source.HERE/'NEGATIVES.json',dict(signature=edition.interface_signature().state_sha256,cases=records,
        nonlethal_louse_keeps_9_block=True,lethal_curl_suppressed=True,wrong_frame_and_wrong_input_refused=True))
    print(len(records),'negative cases passed',flush=True)
if __name__=='__main__':run()
