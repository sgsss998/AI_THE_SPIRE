"""Replay the 367-command start, target every actor, reject all retired positions and replay the original policy."""
from dataclasses import replace
import json
from ...double_split.coordinates import decode,encode
from ...deep_events.v70_encounters.verify import fork_each
from ...ordinary_pairs.horn import cards
from ..following_combat.capture import replay,step,legal
from ..v77 import campaign as audited
from .position import MATCH,HERE,campaign
from . import edition,audit

def run():
    r=campaign.read(MATCH/'followup/6585.json');acts=r['full_prefix'];e,s,previous=replay(edition,r['job'],acts[:-1])
    f=step(s,previous,170);v=f.state.vector;rs=audit.rows(v)
    assert f.policy_mask==f.supported_actions and len(legal(f))==15 and v[1770]==7 and not edition.checks.audit_frame(f) and not edition.checks.audit_transition(previous,170,f)
    assert [r[1] for r in rs]==[16,7,0,22,0,0,110]
    first=campaign.read(HERE/'ORIGINAL_0.json')['rows'][0];assert first['hp']==[int(r[1]) for r in rs]
    assert [a['max'] for a in first['objects']]==[r[2] for r in rs] and [a['dead'] for a in first['objects']]==[not bool(r[6]) for r in rs]
    ids=e._source._backend.CARD_IDS;card=next(i for i,c in enumerate(cards(e)[0]) if ids[c[0]-1]=='Strike_G' and not c[2])
    def branch(target):
        action=encode('play',card,target)
        g=step(s,f,action);rr=audit.rows(g.state.vector)
        hits=[x[1]-y[1] for x,y in zip(rs,rr,strict=True)]
        problems=edition.checks.audit_transition(f,action,g)+edition.checks.audit_frame(g)
        assert not problems,(target,problems)
        actual=campaign.read(HERE/f'ORIGINAL_{target}.json')
        assert hits==actual['damage'],(target,hits,actual['damage'])
        return dict(target=target,aid=action,damage=hits,next_menu=legal(g),agreement=True)
    paths=fork_each([0,1,3,6],branch)
    rejects={}
    for target in (2,4,5):
        a=encode('play',card,target);assert not f.supported_actions[a]
        try:s.step(a,frame_id=f.frame_id,action_version=f.action_version)
        except Exception as err:rejects[target]=type(err).__name__
        else:raise AssertionError(target)
    # Falsify one retained-body flag, identity and target mask at a time.
    false={}
    for name,change in (('corpse_hp',(993+52*2+1,1)),('last_identity',(audit.EXTENSION+52,rs[0][0])),('corpse_as_target',(993+52*2+6,1))):
        vector=list(v);vector[change[0]]=change[1];fake=replace(f,state=replace(f.state,vector=tuple(vector)))
        false[name]=edition.checks.audit_frame(fake);assert false[name]
    campaign.write(HERE/'BRANCHES.json',dict(seed=r['job']['seed'],signature=edition.interface_signature().state_sha256,
        exact_prefix=len(acts),original_order=[a['previous_object'] for a in first['objects']],legal=legal(f),
        physical=[list(z[:10]) for z in rs],real_strike_instance=card,after_shots=paths,ghost_target_rejections=rejects,
        deliberately_invalid=false))
    idx,data=audited.worker(r['job'],edition.__name__,2000);row=json.loads(data)
    assert idx==6585 and row['actions'][:len(acts)]==acts and len(row['actions'])>len(acts) and row['determinism']['matched']
    campaign.write(HERE/'NATURAL.json',dict(seed=r['job']['seed'],signature=edition.interface_signature().state_sha256,actions=row['actions'],
        checked_start=len(acts),trace=row['trace_sha256'],determinism=row['determinism'],cause=row['cause'],ending=row['reason'],
        floor=row['engine_floor'],first_partial=row.get('first_partial'),semantic=row.get('first_semantic_issue'),process_rng=row['process_rng']))
    print('target branches',paths,'ending',len(row['actions']),row['engine_floor'],row['reason'],row['cause'],flush=True)
if __name__=='__main__':run()
