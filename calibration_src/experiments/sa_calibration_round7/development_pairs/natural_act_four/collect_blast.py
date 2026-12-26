"""Use one action prefix from Neow to test the blast, two invalid targets and every legal survivor action."""
from . import arena,cultist_blast
from .collector_purse import edition as old
from ...deep_state.endgame_search import tournament as sim
from ...death_family import session as family
from ...development_pairs.act_two_registered_grids.paired import fork_test
from ...development_pairs.death_causes import blast
from experiments.sa_calibration_round3.fresh.replay import model
from ... import campaign
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump


def branch(e,s,f,a):
    before=model(f,e);g=sim.step(s,f,a);return dict(action=a,after=model(g,e),gaps=list(g.action_gaps),before=before['resources'])

def run():
    q=campaign.read(arena.HERE/'conserved-f50.json')
    e=old.make_engine();s=old.make_session(e);f=s.reset(q['seed'],ascension=20,final_act=True)
    v=cultist_blast.make_engine();n=cultist_blast.make_session(v);g=n.reset(q['seed'],ascension=20,final_act=True)
    blasts=[]
    for i,a in enumerate(q['actions']):
        assert f.supported_actions[a] and g.supported_actions[a]
        if i>=789:
            r=e._raw;w=family.r3.ordinary.observer().inspect(e._source._env)
            selected=[(j,z['powers'].get('CORPSE_EXPLOSION',0)) for j,z in enumerate(w['rows']) if z['targetable'] and z['powers'].get('CORPSE_EXPLOSION')]
            actions={b.policy_id:b.simulator_id for b in r.bindings}
            if selected and a in actions:
                clone=e._source._env.clone();c=e._source._env.clone()
                for j,amt in selected:blast.counter().without_blast(clone,c,j,amt)
                assert c.step(actions[a]);cf=family.r3.ordinary.rows(tuple(c.observe()))
            else:selected=[]
        else:selected=[]
        f=sim.step(s,f,a);g=sim.step(n,g,a)
        if selected:
            now=family.r3.ordinary.observer().inspect(e._source._env)
            for j,amt in selected:
                if now['rows'][j]['hp']==0:
                    cases=[]
                    for k,(oldrow,z) in enumerate(zip(w['rows'],now['rows'])):
                        cases.append(['beyond.AwakenedOne' if k==2 else 'exordium.Cultist',int(cf[k][1]),int(z['max']),int(cf[k][3])])
                    blasts.append(dict(step=i,action=a,victim=j,stacks=amt,input=cases,with_blast=[[z['hp'],z['block']] for z in now['rows']]))
    assert not any(f.supported_actions) and any(g.supported_actions) and not g.done
    legal=[a for a,on in enumerate(g.supported_actions) if on]
    assert not set(range(10,30)).intersection(legal) and any(30<=a<40 for a in legal)
    assert g.state.vector[:3]==f.state.vector[:3] and g.state.vector[12:15]==(1,1,1)
    results=[fork_test(branch,v,n,g,a) for a in legal]
    proof=dict(seed=q['seed'],actions=q['actions'],input_source=q['trace'],old=old.interface_signature().state_sha256,
        new=cultist_blast.interface_signature().state_sha256,old_legal=[],new_legal=legal,
        negative_targets=[0,1],survivor_target=2,branches=results,blast_count=len(blasts),blasts=blasts,java_client=RETAIL)
    assert blasts
    arena.write(arena.HERE/'CULTIST_BLAST_BRANCHES.json',proof)
    print(legal,blasts,flush=True)
if __name__=='__main__':run()
