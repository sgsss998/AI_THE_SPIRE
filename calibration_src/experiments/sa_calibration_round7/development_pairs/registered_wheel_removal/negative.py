"""Check stale and forbidden controls, deck instance mapping and authentic metadata."""
from types import SimpleNamespace
from experiments.sa_calibration_round2.frontiers.session import _local_dependencies
from silent_env.action193 import choice_action
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from . import paired,session,source,edition

def run():
    e,s,f=paired.opening();observed=[];before=source.current(e,f)
    def send(a):return s.step(a,frame_id=f.frame_id,action_version=f.action_version)
    def denied(label,fn,types):
        try:fn()
        except types:observed.append(label)
        else:raise AssertionError(label)
    denied('no extra wheel option',lambda:send(111),UnverifiedSemanticsError)
    first=f;f=paired.apply(e,s,f,110)
    denied('expired wheel input',lambda:s.step(110,frame_id=first.frame_id,action_version=first.action_version),StaleFrameError)
    assert source.current(e,f)['rng']==before['rng']
    f=paired.apply(e,s,f,110);f=paired.apply(e,s,f,110)
    original=session.physical.current_deck(e);raw=e._raw;assert len(original)==22
    assert [int(f.state.vector[2684+j])-203 for j in range(20)]==list(range(1,21))
    for aid,description in [(171,'leave before choosing'),(172,'confirm before choosing'),(173,'undo before choosing'),(choice_action(20),'past last candidate')]:
        denied(description,lambda:send(aid),UnverifiedSemanticsError)
    true=session.physical.grid.witness().describe(e._source._env);real=true['rows'];mock=SimpleNamespace(**vars(session.physical.grid))
    for name,rows in [('swapped duplicate Strike positions',[real[1],real[0],*real[2:]]),('bound protected Curse of the Bell', [*real[:-1],(original[-1][0]-1,False,21)]),('two rows bind one physical card',[real[0],real[0],*real[2:]])]:
        mock.witness=lambda:SimpleNamespace(describe=lambda env:dict(true,rows=rows))
        positions=_local_dependencies(session.physical.positions,grid=mock)
        assert not positions(e,raw,original,4);observed.append(name)
    prev=f;f=paired.apply(e,s,f,choice_action(0))
    denied('expired grid frame',lambda:s.step(choice_action(1),frame_id=prev.frame_id,action_version=prev.action_version),StaleFrameError)
    denied('choose another card without undo',lambda:send(choice_action(1)),UnverifiedSemanticsError)
    denied('wrong action version',lambda:s.step(172,frame_id=f.frame_id,action_version='wrong'),InterfaceMismatch)
    assert session.physical.current_deck(e)==original and e._raw is raw
    source.campaign.write(source.HERE/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,rejected=observed))
    print(len(observed),flush=True)
if __name__=='__main__':run()
