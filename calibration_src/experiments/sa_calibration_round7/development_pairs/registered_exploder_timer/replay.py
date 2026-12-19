"""Check every new coordinate along the path to the Heart against the archived, independent retail packets."""
from hashlib import sha256
import struct
from . import candidate,edition,evidence
from ..natural_act_four.full_victory_audit.compare import raw_frames

def run():
    campaign=evidence.campaign
    seed=evidence.SEED
    path=evidence.arena.HERE/'ACT4_FURTHEST.json'
    plan=campaign.read(path)
    expected={}
    for tag,idx,g in raw_frames():
        rows=[m for m in (g.get('combat_state') or {}).get('monsters',[]) if m['id']=='Exploder']
        if not rows:continue
        mob=(g.get('combat_state') or {})['monsters']
        val=[next((p['amount'] for p in m['powers'] if p['id']=='Explosive' and not m['is_gone']),0) for m in mob]
        assert len(val)<=5
        val+= [0]*(5-len(val))
        if idx in expected:assert expected[idx]==val
        expected[idx]=val
    engine=edition.make_engine();s=edition.make_session(engine);f=s.reset(seed,ascension=20,final_act=True)
    before_s=edition.attacks.make_session();base=before_s.reset(seed,ascension=20,final_act=True)
    groups=[];h=sha256()
    for j,action in enumerate([*plan['actions'],None]):
        parent=candidate.trim(f);values=f.state.vector[candidate.START:]
        assert parent.state.vector==base.state.vector and f.supported_actions==base.supported_actions and f.done==base.done
        assert len(values)==5 and not edition.checks.audit_frame(f)
        assert values==tuple(expected.get(j,[0]*5)),(j,values,expected.get(j))
        h.update(struct.pack('<5b',*values))
        if any(values):groups.append(dict(decision=j,timers=values))
        if action is not None:
            last=f;f=evidence.route.step(s,f,action);base=evidence.route.step(before_s,base,action)
            assert not edition.checks.audit_transition(last,action,f)
    assert f.done and f.state.vector[:3]==(31,66,74) and len(groups)==14
    campaign.write(evidence.HERE/'CHECKED_ROUTE.json',dict(signature=edition.interface_signature().state_sha256,
        parent=edition.attacks.interface_signature().state_sha256,geometry=[3657,224],original=campaign.sha(evidence.SOURCE),
        nonzero=groups,retail_combat_states_with_exploders=len(expected),parent_frames_unchanged=838,
        actions=837,ending=[31,66,74],countdown_sha256=h.hexdigest()))
if __name__=='__main__':run()
