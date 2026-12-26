"""Compare each independently observed original clock and the complete public Gym route."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import gzip,json
from silent_env.runtime import StaleFrameError
from ..registered_slime_and_purge_effects import receipts as prior_receipts
from ..act_two_registered_grids.paired import fork_test
from ..registered_death_lifecycle import horn
from . import controls,edition,model,receipts,timers
from .original import HERE,files
def read(p):return json.load(gzip.open(p))
def native_phases(doc,at):
    slot=1 if at==93 else 2;marker='louse' if at==93 else 'thief';states=doc['states'];updates=doc['updates']
    start=states[f'before_{at}']['frame'];r=updates[start-1];m=r['actors'][slot]
    raw=states[f'before_{at}']['raw']['game_state']['combat_state'];uid=raw['discard_pile'][-1]['uuid']
    flips=[];last=None
    for u in updates[start-1:]:
        if u['mark']!=marker:break
        victim=u['actors'][slot];flight=any(x['uuid']==uid and x['destination']=='DISCARD_PILE' for x in u['flights'])
        state=('flight' if flight else 'landed') if victim['powers'] else 'faded'
        if state!=last:
            flips.append((u['frame'],state));last=state
        if state=='faded':break
    return uid,slot,flips
def timeline(doc):
    assert doc['status']=='settled' and doc['prefix']==132
    out={}
    for at in (93,114):
        uid,k,flips=native_phases(doc,at);states=doc['states'];updates=doc['updates']
        one=states[f'before_{at}']['frame']
        end=states.get(f'elapsed_{at}',states[f'before_{at+1}'])['frame']
        samples=updates[one-1:end];original=samples[0];victim=original['actors'][k]
        if f'elapsed_{at}' in states:
            assert [v for _,v in flips]==['flight','landed','faded'] and one<flips[1][0]<flips[2][0]<=end
            watched=('ui','turn','hp','block','energy','gold','powers','hand','discard','draw','exhaust','selected','ai','card','shuffle','misc','hp_rng','current','queue','card_queue')
            assert not original['current'] and not original['queue'] and not original['card_queue']
            for u in samples:
                assert all(u[key]==original[key] for key in watched),(at,u['frame'],[key for key in watched if u[key]!=original[key]])
                assert {j:obj for j,obj in enumerate(u['actors']) if j!=k}=={j:obj for j,obj in enumerate(original['actors']) if j!=k}
                dead=u['actors'][k];assert all(dead[key]==victim[key] for key in ('object','id','maximum','block','hp','dying','intent','gone'))
                assert dead['hp']==0 and dead['dying'] and dead['gone']
                assert dead['powers']==(victim['powers'] if u['frame']<flips[-1][0] else {})
                assert dead['dead']==(u['frame']>=flips[-1][0])
            if f'landing_{at}' in states:
                split=states[f'landing_{at}']['frame'];assert flips[1][0]<=split<flips[2][0],(at,split,flips)
        out[at]=dict(cast_uuid=uid,actor=victim['id'],slot=k,flips=flips,frames=[one,end])
    return out
def action(gym,a):
    f=gym.frame;assert gym.action_masks()[a] and list(gym.action_masks())==list(f.policy_mask)
    obs,_,done,cut,_=gym.step(a);n=gym.frame
    assert not cut and done==n.done and tuple(obs)==n.state.vector and not edition.checks.audit_transition(f,a,n)
    return n

POWER={'Poison':'POISON','Weakened':'WEAK','Curl Up':'CURL_UP','Angry':'ANGRY','Choked':'CHOKED'}
def compare_state(gym,record,w):
    f=gym.frame;e=gym.engine;v=f.state.vector;g=record['raw']['game_state'];c=g.get('combat_state') or {}
    assert (v[0],v[1],v[2],v[3],v[4])==tuple(g[k] for k in ('current_hp','max_hp','gold','floor','act'))
    actors=timers.actors(v);assert len(actors)==len(w['actors'])
    for r,m in zip(actors,w['actors'],strict=True):
        assert (r[1],r[2],r[3],bool(r[6]))==(m['hp'],m['maximum'],m['block'],not m['gone'])
        assert timers.status(r)=={timers.battle.STATUS[POWER[key]]:n for key,n in m['powers'].items()}
    if not f.done:
        assert (v[900],v[901],int(v[902])+1)==(w['block'],w['energy'],w['turn'])
        assert w['ui']==g['screen_type']=='NONE'
        obs=horn.moves(horn.backend(e._source._env))
        assert all(obs[k]==list(map(int,w[k])) for k in ('ai','shuffle','card'))
        hand,pile=timers.piles.objects(e._source._env)
        for actual,model_cards in ((c['hand'],hand),(c['discard_pile'],pile)):
            assert [(z['id'],z['upgrades'],z['cost']) for z in actual]==[(e._source._backend.CARD_IDS[z[0]-1],z[2],z[4]) for z in model_cards]
def verify(mode,gym,report):
    doc=read(HERE/f'ORIGINAL_{mode}.json.gz');trace=timeline(doc);record=doc['states'];w=doc['updates'];rows=report['rows']
    e=gym.engine;receipt=receipts.with_parent(prior_receipts);notes=[];reject=[]
    for ix in range(92,133):
        source=rows[ix-1];a=source['public_action'];key=f'before_{ix}'
        if key in record:
            r=record[key];frame=w[r['frame']-1]
            clk=gym.frame.strike_clock
            if clk and clk.phase=='after_card' and not frame['actors'][clk.slot]['powers']:
                action(gym,223)
            compare_state(gym,r,frame)
            if ix in (92,113):
                verify_row=dict(before={'raw':r['raw']},after={'raw':record[f'before_{ix+1}']['raw']},aid=a,command=source['command'])
                controls.remember(gym.frame,e,verify_row)
            if ix in (93,114):
                for prefix in ('before','landing','elapsed'):
                    label=f'{prefix}_{ix}'
                    if label not in record:continue
                    r=record[label];phase=w[r['frame']-1];raw={'raw':r['raw']};q=dict(before=raw,aid=223,command=None)
                    wanted=next(value for tick,value in reversed(trace[ix]['flips']) if tick<=r['frame'])
                    while gym.frame.strike_clock.phase!=wanted:
                        old=gym.frame;before=horn.cards(horn.backend(e._source._env));before_rng=horn.moves(horn.backend(e._source._env))
                        now=action(gym,223)
                        assert horn.cards(horn.backend(e._source._env))==before and horn.moves(horn.backend(e._source._env))==before_rng
                        notes.append(receipt.note(old,223,now,len(notes),edition.geometry))
                        try:gym.session.step(223,frame_id=old.frame_id,action_version=old.action_version)
                        except StaleFrameError:pass
                        else:raise AssertionError('Expired clock accepted')
                    compare_state(gym,r,phase)
                    if wanted=='faded':
                        assert not gym.action_masks()[223] and controls.event(gym.frame,e,q) is None
                    else:
                        evidence=controls.event(gym.frame,e,q);assert evidence and evidence['card_uuid']==trace[ix]['cast_uuid']
                        expected='discard_landing' if wanted=='flight' else 'corpse_fade'
                        assert evidence['operation']==expected
                        mock=SimpleNamespace(model_to_original=lambda *x:None,original_action=lambda *x:(None,None),inspect=lambda *x:{'unmatched_model_actions':[222,223]})
                        bound=controls.controls(mock);cmd=bound.model_to_original(223,q,gym.frame,e)
                        assert bound.original_action(dict(q,command=cmd),gym.frame,e)==(223,evidence)
                        assert bound.inspect(gym.frame,e,q)['unmatched_model_actions']==[222]
                        if prefix=='before':
                            changed=deepcopy(raw);changed['raw']['game_state']['combat_state']['discard_pile'][-1]['uuid']='wrong UUID'
                            assert not controls.event(gym.frame,e,dict(before=changed));reject.append(f'{ix}-wrong strike')
                            wrong=deepcopy(raw);wrong['raw']['game_state']['combat_state']['monsters'][trace[ix]['slot']]['powers']=[]
                            assert not controls.event(gym.frame,e,dict(before=wrong));reject.append(f'{ix}-unexpected power')
                assert tuple(gym.frame.strike_clock.head)==tuple(timers.actors(gym.frame.state.vector)[trace[ix]['slot']][:7])
        if a is not None:action(gym,a)
    terminal=record['terminal'];compare_state(gym,terminal,w[terminal['frame']-1]);assert gym.frame.done and not gym.action_masks().any()
    assert len(gym.frame.faded_terminal)==2
    if notes:
        shape=edition.geometry.describe(edition.interface_signature())
        receipt.verify_extra(dict(model_interface=dict(version=shape.version,actions=224,observation=3657),actions=[223]*len(notes),extended_actions=notes),shape,lambda *_:None)
    return dict(original=files.sha(HERE/f'ORIGINAL_{mode}.json.gz'),trace=trace,waits=notes,rejected=reject,elapsed_states=len(w),terminal=list(gym.frame.state.vector[:5]))
def run(modes):
    report=read(model.parent.HERE/'originals/23.json.gz')
    gym=edition.SilentA20(process_master='native-two-clock-proof');gym.reset(seed=report['seed'])
    for r in report['rows'][:91]:
        if r['public_action'] is not None:action(gym,r['public_action'])
    with edition.geometry.for_runtime(edition),edition.geometry.using(edition.interface_signature()):
        results={m:fork_test(verify,m,gym,report) for m in modes}
    files.write(HERE/'PAIRED.json',dict(signature=edition.interface_signature().state_sha256,branches=results,original_inputs=132))
    print([(m,r['elapsed_states'],len(r['waits'])) for m,r in results.items()],flush=True)
if __name__=='__main__':
    import sys
    run(sys.argv[1:] or ('immediate','hold','split'))
