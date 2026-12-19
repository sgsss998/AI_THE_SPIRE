"""Verify the queued shape damage and the separate original Panache countdown."""
import gzip
import json
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
from ...automaton.verify import at,step
from ...first import read,write
from . import session,candidate
P=Path(__file__).resolve().parent
def run():
    original=P/'VANILLA.json.gz'
    with gzip.open(original) as inp:
        capture=json.load(inp)
    rows=capture['rows']
    info=[]
    for r in rows:
        raw=r['snapshot']['game_state']['combat_state']
        powers=raw['player']['powers']
        left=next((x['amount'] for x in powers if x['id']=='Panache'),0)
        info.append(dict(counter=left,actors=[(x['current_hp'],x['block']) for x in raw['monsters']],command=r['command']))
    assert [i['counter'] for i in info]==[0,5,4,3,2,1,5]
    assert all(r['actors']==[(44,9),(43,9),(42,9)] for r in info[:-1])
    assert info[-1]['actors']==[(43,0),(42,0),(41,0)]
    rec=read(P.parent/'feast-jaws.json')
    e,s,f=at(candidate,rec['seed'],rec['actions'][:-1])
    before=f
    sel=e._raw.choice_metadata['selection']
    assert sel['task_name']=='DISCARD'
    f=step(s,f,rec['actions'][-1]);v=f.state.vector
    assert rec['actions'][-1]==172 and session.settled(before,f,sel,172)
    native=read(P.parent/'feast-f48-probe.json')['states'][-1]
    buttons=[a for a,bit in enumerate(f.supported_actions) if bit]
    assert not native['buttons'] and buttons==[3,20,21,30,31,105,170]
    assert f.policy_mask==f.supported_actions and not f.action_gaps
    for k,new in ((974,0),(1046,26),(1100,63),(994,1)):
        bad=list(v);bad[k]=new
        assert not session.settled(before,replace(f,state=replace(f.state,vector=tuple(bad))),sel,172)
    assert not session.settled(before,f,dict(sel,task_name='RETAIN'),172) and not session.settled(before,f,sel,170)
    g=step(s,f,30)
    assert g.state.vector[994]==0 and g.state.vector[1046]==25 and g.state.vector[1098]==20 and g.state.vector[1100]==62
    # Terror must target the third actor, whose artifact absorbs the 99 Vulnerable application.
    artifact=session.family.STATUS['ARTIFACT']
    assert v[1097+artifact]==3 and g.state.vector[1097+artifact]==2
    write(P/'RESULT.json',dict(seed=rec['seed'],natural_inputs=len(rec['actions']),old_public=native['buttons'],
         calibrated_public=buttons,queued_damage=int(v[974]),native_card_countdown=info,original_sha256=sha256(original.read_bytes()).hexdigest(),
         build_sha256=sha256((P/'session.py').read_bytes()).hexdigest(),negative_controls=6,actual_target=2,
         artifact_before=v[1097+artifact],artifact_after=g.state.vector[1097+artifact],gaps=f.action_gaps,
         coverage='Real Panache cycle on three Jaw Worms. Separately, from Neow to F48 in the simulator, a discard confirmation resolves the same ten all-enemy damage on three shapes.'))
if __name__=='__main__':run()
