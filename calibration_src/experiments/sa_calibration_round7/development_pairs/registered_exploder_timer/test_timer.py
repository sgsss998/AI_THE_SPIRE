import json
from dataclasses import replace
from hashlib import sha256
import pytest
from . import candidate,edition,evidence
from ...background_native.offscreen_probe import RETAIL

def test_original_turn_skip_and_signed_sources():
    p=evidence.HERE
    whole=evidence.campaign.read(p/'CHECKED_ROUTE.json')
    assert whole['signature']==edition.interface_signature().state_sha256
    assert whole['actions']==837 and whole['parent_frames_unchanged']==838 and len(whole['nonzero'])==14
    native=evidence.campaign.read(p/'VAULT.json')
    for name in ('regular','skipped'):
        doc=native[name]
        assert doc['source']==RETAIL and doc['status']=='settled'
        assert doc['fixture_sources']['RetailTimerRoom.java']==evidence.campaign.sha(p/'RetailTimerRoom.java')
        assert doc['rows'][-1]['turn']==2
    assert native['peer']==evidence.campaign.sha(p/'vault_peer.py')
    assert native['second_turn_countdowns']==[[[2]],[[3]]]
    assert native['regular']['rows'][0]['enemies']==native['skipped']['rows'][0]['enemies']
    pair=evidence.campaign.read(p/'PAIR.json')
    assert pair['same_S']==3652 and pair['same_A']==224 and pair['old_differences']==[]
    assert [r[-1] for r in pair['turns']]==[3,2]

def test_presence_range_and_expired_steps():
    e=edition.make_engine();s=edition.make_session(e);f=s.reset(evidence.SEED,ascension=20,final_act=True)
    not_playing=replace(f,state=replace(f.state,vector=f.state.vector[:-5]+(3,0,0,0,0)))
    assert any(issue.get('kind')=='exploder_timer' for issue in edition.checks.audit_frame(not_playing))
    with pytest.raises(ValueError):candidate.trim(replace(f,state=replace(f.state,state_version='earlier')))
    actions=evidence.campaign.read(evidence.arena.HERE/'ACT4_FURTHEST.json')['actions']
    for action in actions[:581]:f=evidence.route.step(s,f,action)
    assert f.state.vector[-5:]==(0,0,3,0,0)
    for invalid in (0,4,-1):
        broken=replace(f,state=replace(f.state,vector=f.state.vector[:-5]+(0,0,invalid,0,0)))
        assert any(issue.get('slot')==2 for issue in edition.checks.audit_frame(broken))
    with pytest.raises(ValueError):candidate.reader().read(e._source._env,f.engine_steps-1)
