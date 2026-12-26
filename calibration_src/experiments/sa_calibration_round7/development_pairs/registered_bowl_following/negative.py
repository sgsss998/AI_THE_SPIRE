"""Verify local physical scope without accepting lookalike bottles, enemies, rooms or card offers."""
from dataclasses import replace
from types import SimpleNamespace
from . import capture,edition,session
from ..following_combat.capture import replay
def run():
    p=capture.HERE
    base=capture.campaign.read(p/'CASE_2499.json')
    e,s,f=replay(edition,base['job'],base['inputs'])
    owner=e._inner.delegate._reward
    assert session.check_bomb(replace(f,action_gaps=('native_reward_legal_oracle_partial',),policy_mask=None),owner)
    frame=replace(f,action_gaps=('native_reward_legal_oracle_partial',),policy_mask=None)
    flags=list(frame.supported_actions);flags[70]=True
    assert not session.check_bomb(replace(frame,supported_actions=tuple(flags)),owner)
    assert not session.check_bomb(replace(frame,action_gaps=('different_page',)),owner)
    assert not session.check_bomb(replace(frame,engine_steps=frame.engine_steps-1),owner)
    assert not session.check_bomb(frame,SimpleNamespace())
    guard=capture.campaign.read(p/'CASE_1096.json')
    e,s,f=replay(edition,guard['job'],guard['inputs'])
    raw=e._raw.raw_base
    assert session.assets(raw)
    invalid=[]
    for label,offset in (('floor',3),('act',4),('ascension',5),('belt width',16)):
        values=list(raw);values[offset]+=1
        assert not session.assets(values)
        invalid.append(label)
    v=list(raw);v[17]=session.BOMB;assert not session.assets(v)
    v=list(raw);v[32:112]=[0]*80;assert not session.assets(v)
    capture.campaign.write(p/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,
         controls=['unexpected drink action','different gap','stale frame','wrong owner',*invalid,'different bottle','missing original relics']))
if __name__=='__main__':run()
