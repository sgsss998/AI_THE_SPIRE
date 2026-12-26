"""Check that unsupported targets, duplicate potion use, forged choices and stale requests cannot advance combat."""
from dataclasses import replace
from . import source,edition,session

def rejected(name,call,items):
    try:call()
    except (ValueError,RuntimeError):items.append(name)
    else:raise AssertionError(name)

def run():
    cases=source.cases();results=[];sig=edition.interface_signature().state_sha256
    for c in cases:
        e,s,f=source.old.hand.replay(edition,c['job'],c['prefix']);env=e._source._env;raw=e._raw
        w=session.active(e,f);assert w and w.certified and f.offer_phase=='open'
        previous_steps=env.steps;previous_raw=raw.raw_base;previous_cards=session.old.effects.extension().cards(env);previous_random=session.old.effects.extension().rng(env)
        bad=[];wrong=1-w.slot
        for name,a,frame,version in [('foreign target',75+w.slot,f.frame_id,f.action_version),('empty bottle',105+wrong,f.frame_id,f.action_version),
                ('unknown action',len(f.supported_actions),f.frame_id,f.action_version),('boolean',True,f.frame_id,f.action_version),
                ('obsolete frame',110,'obsolete',f.action_version),('wrong contract',110,f.frame_id,'obsolete')]:
            rejected(name,lambda:s.step(a,frame_id=frame,action_version=version),bad)
        for name,st,slot,wire in [('physical step',env.steps+1,w.slot,w.wire),('physical empty slot',env.steps,wrong,w.wire),('physical bottle kind',env.steps,w.slot,w.wire+1)]:
            rejected(name,lambda:session.kernel().take(env,st,slot,wire,False),bad)
        if session.old.POT[w.wire]=='FAIRY_POTION':
            rejected('passive Fairy',lambda:session.kernel().take(env,env.steps,w.slot,w.wire,True),bad)
        assert session.faces(e,f,'COLORLESS') is None;bad.append('wrong offer class')
        def tamper(name,frame):
            assert edition.checks.audit_frame(frame),name
            bad.append(name)
        tamper('unearned target',replace(f,buttons=f.buttons+(75,)))
        tamper('hidden occupied-belt operation',replace(f,buttons=()))
        tamper('invented complete menu phase',replace(f,offer_phase='second'))
        masked=list(f.supported_actions);masked[176]=True
        tamper('spurious card',replace(f,supported_actions=tuple(masked)))
        assert env.steps==previous_steps and e._raw is raw and raw.raw_base==previous_raw and session.old.effects.extension().cards(env)==previous_cards and session.old.effects.extension().rng(env)==previous_random
        if f.spore_clock:
            rejected('death timer frozen while a discovery offer is open',lambda:s.step(223,frame_id=f.frame_id,action_version=f.action_version),bad)
            tamper('different dead object',replace(f,spore_clock=replace(f.spore_clock,slot=1-f.spore_clock.slot)))
            old_e,old_s,early=source.old.hand.replay(edition,c['job'],c['prefix'][:-1])
            assert early.spore_clock and early.supported_actions[223]
            late=source.old.hand.step(old_s,early,223);assert session.spores.delta(early,late)
            from . import receipts
            sigobj=edition.interface_signature()
            with edition.geometry.for_runtime(edition),edition.geometry.using(sigobj):
                receipt=receipts.note(early,223,late,0,edition.geometry);shape=edition.geometry.current()
                base=dict(model_interface=dict(version=shape.version,actions=shape.actions,observation=shape.width),actions=[223])
                receipts.verify_extra(dict(base,extended_actions=[receipt]),shape,lambda *_:None)
                try:receipts.verify_extra(dict(base,extended_actions=[dict(receipt,powers=[[37,2]])]),shape,lambda *_:None)
                except AssertionError:bad.append('forged original power expiry receipt')
                else:raise AssertionError('A forged death timer receipt was accepted')
            rejected('second idle without a timer',lambda:old_s.step(223,frame_id=late.frame_id,action_version=late.action_version),bad)
        actual=min(w.bottle());n=source.old.hand.step(s,f,actual)
        assert not edition.checks.audit_transition(f,actual,n) and not edition.checks.audit_frame(n)
        rejected('consumed frame',lambda:s.step(110,frame_id=f.frame_id,action_version=f.action_version),bad)
        for a in (70+w.slot,105+w.slot):rejected('consumed potion '+str(a),lambda:s.step(a,frame_id=n.frame_id,action_version=n.action_version),bad)
        if actual<75:
            vector=list(n.state.vector);offset=next(j for j in range(session.START,session.START+50) if vector[j]);vector[offset]=0
            tamper('erased queued bottle',replace(n,state=replace(n.state,vector=tuple(vector))))
        results.append(dict(index=c['index'],rejected=bad));print(c['index'],len(bad),flush=True)
    d=source.HERE/'replays'/sig;d.mkdir(parents=True,exist_ok=True);source.files.write(d/'CONTROLS.json',dict(signature=sig,cases=results))
if __name__=='__main__':run()
