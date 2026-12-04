from dataclasses import replace
from . import capture,edition,session,paired,original

def test_the_five_physical_selection_paths():
    for branch in original.PLANS:
        paired.run(branch)

def test_unrelated_actions_leave_pending_count_untouched():
    data=capture.campaign.read(capture.HERE/'INPUT.json')
    e,s,f=capture.replay(edition,data['job'],data['prefix'][:-1])
    raw=e._current
    k=session.kernel()
    assert not k.prepare(e._source._env,raw.engine_steps-1,2)
    assert not k.prepare(e._source._env,raw.engine_steps,-1)
    assert not k.prepare(e._source._env,raw.engine_steps,0)
    assert not session.trigger(raw,e,2,'old',raw.action_version)
    assert not session.trigger(raw,e,2,raw.frame_id,'old')
    assert not session.trigger(raw,e,False,raw.frame_id,raw.action_version)
    upgraded=list(raw.state.vector);upgraded[1254+6*2]=1
    altered=replace(raw,state=replace(raw.state,vector=tuple(upgraded)))
    assert not session.trigger(altered,e,2,raw.frame_id,raw.action_version)
    current=capture.step(s,f,2)
    assert current.page==capture.choices.HAND_PAGE
    assert not k.prepare(e._source._env,e._raw.engine_steps,2)

def test_registered_natural_result():
    report=capture.campaign.read(capture.HERE/'NATURAL.json')
    assert report['signature']==edition.interface_signature().state_sha256
    assert report['outcome']=='loss' and report['incomplete']==0 and report['actions']==199
    assert report['replay']==capture.campaign.sha(capture.HERE/'ROUTE.json.gz')
