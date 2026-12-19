from ..following_combat.capture import replay,step
from . import original,candidate,session

def run(module=candidate, ids=original.IDS, route_for=None):
    db=original.capture.d;cases=[]
    for i in ids:
        route=route_for(i)[0] if route_for else original.origin(i)[1]
        record=original.read_packed(route);e,s,f=replay(module,record['source_job'],record['inputs'][:-1])
        env=e._source._env;inspect=session.family.r3.ordinary.observer().inspect;pre=inspect(env)
        variants=[env.clone(),env.clone(),env.clone()];wire=next(b.simulator_id for b in e._raw.bindings if b.policy_id==170)
        assert session.settled(pre) and f.supported_actions[170]
        altered=variants[1];rejected=[];dead=[]
        for j,r in enumerate(pre['rows']):
            args=(pre['turn'],altered.steps,j,session.family.MONSTERS[r['id']],r['max'])
            if r['targetable']:
                assert not session.editor().clear_retired(altered,*args);rejected.append(dict(slot=j,reason='live'))
            else:
                assert not session.editor().clear_retired(altered,pre['turn']+1,*args[1:]);rejected.append(dict(slot=j,reason='different turn'))
                assert session.editor().clear_retired(altered,*args);dead.append(j)
        assert dead and len(rejected)==len(pre['rows'])
        kinds=[r.get('powers',{}) for r in pre['rows']]
        assert all(not inspect(altered)['rows'][j]['powers'] for j in dead)
        assert variants[0].step(wire) and altered.step(wire)
        after=step(s,f,170);post=inspect(env);actual,control=inspect(variants[0]),inspect(altered)
        assert session.identity(pre)==session.identity(post) and actual==post and tuple(variants[0].observe())==tuple(env.observe())
        receipt=session.control(variants[2],wire,pre,env)
        live=[m for j,m in enumerate(post['rows']) if j not in dead]
        cases.append(dict(index=i,source=db.sha(route),steps=after.engine_steps,turns=[pre['turn'],post['turn']],
            physical_before=kinds,cleared_slots=dead,live_actors_after=live,same_live_actors=[m for j,m in enumerate(control['rows']) if j not in dead]==live,
            same_rng=session.causal.blast.counter().same_streams(altered,env),same_other_state=session.causal.other_state_matches(altered,env),
            raw_after=[post['rows'][j]['powers'] for j in dead],counterfactual_after=[control['rows'][j]['powers'] for j in dead],
            causal_pass=receipt,rejected_wrong_targets=rejected,menu=[k for k,b in enumerate(after.supported_actions) if b],gaps=list(after.action_gaps)))
    sig=module.interface_signature().state_sha256
    folder=original.HERE/'proofs'/sig;folder.mkdir(parents=True,exist_ok=True)
    db.write(folder/'PROOFS.json',dict(signature=sig,cases=cases))
    print([(z['index'],z['causal_pass'],z['gaps']) for z in cases],flush=True)
if __name__=='__main__':
    from . import on_a39,cohort
    run(on_a39,(4568,5809,5886,6058,6362,6743,8853),cohort.record)
