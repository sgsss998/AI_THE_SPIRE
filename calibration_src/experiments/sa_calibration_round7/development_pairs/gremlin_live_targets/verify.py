"""Replay seed 6585 and challenge physical identity, live-only selection, queued deaths, and original RNG."""
from copy import deepcopy
from dataclasses import replace
from tempfile import TemporaryDirectory
from . import edition,coordinates,session
from .position import HERE,campaign,position
from ..following_combat.capture import replay,step,legal
from ...deep_events.v70_encounters.verify import fork_each
from experiments.sa_calibration_round2.diagnostic_slime.probe import powers
from experiments.sa_calibration_round3.fresh.replay import hand

def run():
    src=campaign.read(position.MATCH/'followup/6585.json');acts=campaign.read(position.HERE/'NATURAL.json')['actions']
    rt=campaign.read(HERE/'ORIGINAL_WITH_RNG.json');plain=campaign.read(HERE/'ORIGINAL.json')
    assert {r['count'] for r in rt['rows']}=={7,9,11,13}
    assert [(r['mode'],r['count'],r.get('actors'),r.get('random_pairs'),r.get('input')) for r in plain['rows']]==[(r['mode'],r['count'],r.get('actors'),r.get('random_pairs'),r.get('input')) for r in rt['rows']]
    e,s,prev=replay(edition,src['job'],acts[:-1]);f=step(s,prev,acts[-1]);assert len(legal(f))==11 and not edition.checks.audit_frame(f) and not edition.checks.audit_transition(prev,acts[-1],f)
    w=session.family.r3.ordinary.observer().inspect(e._source._env)
    with TemporaryDirectory() as tmp:probe=position.build(tmp,HERE/'random.cpp','_r7_live_gremlin_random')
    source=rt['rows'];branches={};retired=set();rejections={};shots={}
    for count,selected in [(7,[0,1,3,6]),(9,[0,1,4,8]),(11,[0,1,5,10]),(13,[0,1,6,12])]:
        pre=next(r for r in source if r['count']==count and r['mode'] in ('prior','play'));actors=pre['actors']
        assert len(actors)==count and all(a['dead'] and a['hp']==0 for a in actors if a['object'] in retired)
        retired.update(a['object'] for a in actors if a['dead'])
        live=[not actors[i]['dead'] for i in selected];draws,ct,*_=probe.draw(e._source._env,live,64,61714+count,[])
        observed=[actors[selected[j]]['object'] for j in draws]
        assert ct==64 and pre['random_pairs']==[[k,k] for k in observed]
        assert set(observed)=={a['object'] for a in actors if not a['dead']}
        branches[count]=dict(killed_historical_ids=sorted(retired),draws_compared=ct,eligible=list(sorted(set(observed))),restored_slots=selected)
        if count==7:continue
        post=next(r for r in source if r['count']==count and r['mode']=='settled')
        assert [a['object'] for a in actors]==[a['object'] for a in post['actors']]
        hp=[a['hp']-b['hp'] for a,b in zip(actors,post['actors'])];poison=[b['poison']-a['poison'] for a,b in zip(actors,post['actors'])]
        assert all(not hp[i] and not poison[i] for i,a in enumerate(actors) if a['dead'])
        if count==9:assert hp==[0]*8+[6]
        if count==11:assert hp==[0 if a['dead'] else 8 for a in actors]
        if count==13:
            batch=probe.draw(e._source._env,live,3,1,list(map(int,pre['card_rng'])))
            expected=[3*batch[0].count(selected.index(i)) if i in selected else 0 for i in range(count)]
            assert poison==expected and list(batch[1:])==list(map(int,post['card_rng'])),(poison,expected,batch,post['card_rng'])
        branches[count].update(damage=hp,poison=poison,command=pre['input'])
    pre=next(r for r in source if r['count']==9 and r['mode']=='play');native=pre['native']
    expect={0:0,1:1,4:2,8:3};assert coordinates.live_rows(native,f,e)==expect
    rejected=next(r for r in source if r['mode']=='denied');assert 'cannot be played' in rejected['error']
    # The first original strike probes intentionally have a different hand. Refuse to map them.
    assert coordinates.retail_action(pre['input'],native,f,e) is None
    # Populate an explicit synthetic original-hand control; the four actors themselves are the real original sequence.
    synthetic=deepcopy(native);synthetic['combat_state']['hand']=[dict(id=k,upgrades=u) for k,u in hand(f,e)]
    for combat_id,model_id in expect.items():
        for hand_id in (0,4):
            cmd=f'play {hand_id+1} {combat_id}';aid=coordinates.retail_action(cmd,synthetic,f,e)
            assert aid==coordinates.encode('play',hand_id,model_id) and coordinates.retail_command(aid,synthetic,f,e)==cmd
            shots[cmd]=aid
    for i in (2,3,5,6,7,9,-1):
        assert coordinates.retail_action(f'play 1 {i}',synthetic,f,e) is None
    for label,alter in [('resurrection',lambda z:z['rows'][1].update(half_dead=True)),('escape',lambda z:z['rows'][1].update(will_escape=True)),('foreign_foe',lambda z:z['rows'][1].update(id='DARKLING')),('swapped_storage',lambda z:z['physical_order'].__setitem__(0,2))]:
        bad=deepcopy(w);alter(bad);assert session.occupied(bad) is None;rejections[label]=True
    for key in ('end_queued','turn_ended','card_queue'):
        assert not session.stable(dict(w,**{key:1}));rejections[key]=True
    for label,alter in [('one_extra_live',lambda a:a[2].update(current_hp=2,is_gone=False)),('pending_revive',lambda a:a[2].update(half_dead=True)),('wrong_boss_hp',lambda a:a[8].update(current_hp=77)),('same_face_different_max',lambda a:a[4].update(max_hp=12))]:
        bad=deepcopy(synthetic);alter(bad['combat_state']['monsters']);assert coordinates.live_rows(bad,f,e) is None;rejections[label]=True
    def fire(a):
        z=step(s,f,a);return dict(a=a,hp_before=[int(x[1]) for x in session.family.r3.ordinary.rows(f.state.vector)[:4]],hp_after=[int(x[1]) for x in session.family.r3.ordinary.rows(z.state.vector)[:4]],problems=edition.checks.audit_frame(z)+edition.checks.audit_transition(f,a,z))
    shots_out=fork_each(legal(f),fire)
    assert all(not z['problems'] for z in shots_out)
    campaign.write(HERE/'VERIFIED.json',dict(seed=src['job']['seed'],observed_waves=branches,model_hand=hand(f,e),player_powers=powers([],f.state.vector,898,'player')['model'],
        original_denial=rejected,synthetic_hand_coordinate_round_trips=shots,deliberate_negative_controls=rejections,policy_forks=shots_out,
        recovered_actions=legal(f),qualified_signature=edition.interface_signature().state_sha256))
    print('Passed four formations, 256 draws, real three-bounce RNG endpoint, and all eleven public action branches.',flush=True)
if __name__=='__main__':run()
