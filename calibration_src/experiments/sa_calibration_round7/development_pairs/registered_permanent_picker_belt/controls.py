"""Reject invented belt/target actions and retain the registered original identity and clock."""
from dataclasses import replace
from ..registered_hand_bottle_rules.bark import souls
from ..registered_selection_controls import timing
from ...deep_state.roster_offers.gate import verify_extra
from . import source,complete,receipts,memory

def run():
    sig=complete.interface_signature();folder=source.HERE/'replays'/sig.state_sha256;folder.mkdir(parents=True,exist_ok=True);out=[]
    for i in (4118,4948,7710):
        c=source.files.read(source.HERE/f'CASE_{i}.json');e,s,f=source.old.hand.replay(complete,c['job'],c['prefix']);before=f;ids=f.grid_clock
        assert len(ids)==(2 if i==7710 else 1) and souls.decode(f.state.vector)==(ids,-1) and f.supported_actions[223]
        def invalid(a,frame):
            assert not frame.supported_actions[a]
            try:s.step(a,frame_id=frame.frame_id,action_version=frame.action_version)
            except (ValueError,RuntimeError):return True
            raise AssertionError(('disabled input accepted',i,a))
        for a in (76,96,171,172,173,179):invalid(a,f)
        if i==4948:invalid(70,f)
        raw,extra=e._memory_bottle_controls
        assert memory.context(e,raw)==extra
        e._memory_belt_origin_checked=False
        assert memory.context(e,raw) is None
        e._memory_belt_origin_checked=True
        def mutate(k,value):
            x=list(raw.state.vector);x[k]=value;return replace(raw,state=replace(raw.state,vector=tuple(x)))
        for name,frame in [('foreign relic',mutate(32,-1)),('new bottle',mutate(17,999)),('different capacity',mutate(16,3)),('additional unresolved cause',replace(raw,action_gaps=(memory.GAP,'other'))),('another source frame',replace(raw,engine_steps=raw.engine_steps+1))]:assert memory.context(e,frame) is None,(i,name)
        notes=[]
        with complete.geometry.for_runtime(complete),complete.geometry.using(sig):
            shape=complete.geometry.current()
            while f.grid_clock:
                b=f;f=source.old.hand.step(s,f,223);assert not complete.checks.audit_frame(f) and not complete.checks.audit_transition(b,223,f)
                notes.append(receipts.note(b,223,f,len(notes),complete.geometry))
            row=dict(actions=[223]*len(notes),extended_actions=notes,model_interface=dict(version=shape.version,actions=shape.actions,observation=shape.width));receipts.verify_extra(row,shape,verify_extra)
            for broken in [notes[:-1],[dict(notes[0],pending=[-1]),*notes[1:]],notes+notes[:1]]:
                try:receipts.verify_extra(dict(row,extended_actions=broken),shape,verify_extra)
                except (ValueError,AssertionError):pass
                else:raise AssertionError('Missing or altered wait passed')
        invalid(223,f)
        try:s.step(110,frame_id=before.frame_id,action_version=before.action_version)
        except memory.StaleFrameError:pass
        else:raise AssertionError('A retired input frame was reusable')
        out.append(dict(index=i,original_flights=list(ids),receipts=notes,unverified_inputs_rejected=[76,96,171,172,173,179],scope_mutations_rejected=6,stale_frame_rejected=True))
    source.files.write(folder/'CONTROLS.json',dict(signature=sig.state_sha256,cases=out));print('controls',sig.state_sha256,flush=True)
if __name__=='__main__':run()
