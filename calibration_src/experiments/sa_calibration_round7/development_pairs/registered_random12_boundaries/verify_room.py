"""Exercise every available Ranwid menu option and reject stale and in-room potion actions."""
import gzip
import json
from ..following_combat.capture import legal,step
from ..registered_family_candidate import campaign
from . import candidate,session
from .original import HERE

def run():
    base=json.load(gzip.open(HERE.parent/'registered_emerald_comparison/originals/12.json.gz'))
    source=campaign.files.HERE/'background_native/development/random12/recording/ACTIONS.jsonl'
    trace=[json.loads(x) for x in source.read_bytes().splitlines()]
    receipts={}
    for choice,label in ((110,'give_potion'),(111,'give_card'),(112,'attack')):
        e=candidate.make_engine()
        controller=candidate.make_session(e)
        f=controller.reset(base['seed'])
        for row in base['rows'][:89]:
            if row['index']==89:
                assert f.state.vector[6]==5 and f.state.vector[9]==0 and all(f.supported_actions[a] for a in (71,105,106))
            f=step(controller,f,row['public_action'])
        assert legal(f)==[110,111,112]
        native=trace[89]['after']['raw'] if choice==110 else json.load(gzip.open(HERE/f'RETAIL_{label}.json.gz'))['after']
        ng=native['game_state']
        out=step(controller,f,choice)
        assert ng['screen_type']=='EVENT' and ng['choice_list']==['leave'] and ng['screen_state']['event_id']=='WeMeetAgain'
        assert out.page==session.LEAVE and legal(out)==[110] and out.state.vector[9]==session.EVENT
        assert (out.state.vector[0],out.state.vector[1],out.state.vector[2],out.state.vector[22],out.state.vector[23])==(ng['current_hp'],ng['max_hp'],ng['gold'],len(ng['deck']),len(ng['relics']))
        rejected=[]
        for a in (71,106):
            try:controller.step(a,frame_id=out.frame_id,action_version=out.action_version)
            except ValueError:rejected.append(a)
            else:raise AssertionError(('illegal drink or discard',a))
        mapped=step(controller,out,110)
        assert not any(mapped.supported_actions[i] for i in range(len(mapped.supported_actions)) if session.potion_action(i))
        assert mapped.state.vector[6:10]==(5,0,3,session.EVENT) and mapped.policy_mask==mapped.supported_actions
        assert mapped.engine_steps==out.engine_steps and mapped.frame_id!=out.frame_id
        try:controller.step(110,frame_id=out.frame_id,action_version=out.action_version)
        except session.grid.StaleFrameError:pass
        else:raise AssertionError('Expired Leave action advanced the map')
        for a in (71,106):
            try:controller.step(a,frame_id=mapped.frame_id,action_version=mapped.action_version)
            except ValueError:rejected.append(a)
            else:raise AssertionError(('map potion action accepted',a))
        new=step(controller,mapped,110)
        assert new.state.vector[3]==5 and new.state.vector[9]!=session.EVENT
        assert new.supported_actions[71] and new.supported_actions[106]
        receipts[label]=dict(option=choice,hp=int(out.state.vector[0]),gold=int(out.state.vector[2]),
            cards=int(out.state.vector[22]),relics=int(out.state.vector[23]),original_event=ng['screen_state']['event_id'],
            leave=legal(out),map=legal(mapped),blocked_by_executor=rejected,rejected_stale=True,next_room=legal(new))
    current=json.load(gzip.open(HERE/'originals/12.json.gz'))
    for r in current['rows'][88:93]:
        assert not r['before'] and not r['after']
        assert not any(r['action_review'][k] for k in ('unbound','missing','unmatched_model_actions'))
    assert current['checked_original_inputs']==current['original_inputs']==428
    report=dict(signature=candidate.interface_signature().state_sha256,source=campaign.files.sha(source),
                original_inputs=428,native_branches=receipts,field_groups=current['field_group_checks'],
                complete_round=current['terminal_pairs'],remaining=current['unbound_or_different'])
    campaign.files.write(HERE/'ROOM.json',report)
    print('Verified',len(receipts),'independent room choices',flush=True)

if __name__=='__main__':run()
