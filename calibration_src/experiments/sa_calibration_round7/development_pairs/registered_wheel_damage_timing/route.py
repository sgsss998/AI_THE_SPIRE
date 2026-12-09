"""Replay real commands through the public interface; identify the next distinct unresolved command."""
import gzip,json
from . import candidate,session,source
from .original import HERE,files,native

def run():
    published=json.loads(gzip.decompress(source.SOURCE.read_bytes()));journal=native.archive(23)/'ACTIONS.jsonl'
    history=[json.loads(x) for x in journal.read_bytes().splitlines()]
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(published['seed'])
    checks=[];end=None
    for step,entry in zip(history,published['rows']):
        assert step['index']==entry['index'] and step['command']==entry['command']
        before=step['before']['raw']['game_state'];after=step['after']['raw']['game_state']
        i=step['index'];a=entry.get('public_action')
        if a is None:
            if i in (48,49) and f.page==session.PAGES[i-46] and before['choice_list'] in (['prize?'],['leave']) and step['command']=='choose 0':a=110
            else:
                end=dict(index=i,cmd=entry['command'],page=f.page);break
        metrics=lambda g:[g['current_hp'],g['max_hp'],g['gold'],g['floor'],g['act']]
        assert list(f.state.vector[:5])==metrics(before),(i,'before',f.page,f.state.vector[:5],metrics(before))
        assert f.supported_actions[a],(i,a,f.page)
        previous=f;f=source.step(s,f,a)
        assert list(f.state.vector[:5])==metrics(after),(i,'after',f.page,f.state.vector[:5],metrics(after))
        if 45<=i<=50:
            assert not candidate.checks.audit_frame(f) and not candidate.checks.audit_transition(previous,a,f)
            checks.append(dict(index=i,command=step['command'],action=a,before=previous.page,after=f.page,
                               hp=int(f.state.vector[0]),legal=source.legal(f),physical_steps=f.engine_steps))
    assert len(checks)==6 and end and end['index']==118
    out=dict(signature=candidate.interface_signature().state_sha256,journal=files.sha(journal),reference=files.sha(source.SOURCE),seed=published['seed'],
             checked_inputs=117,total_original_inputs=len(history),resource_pairs=234,wheel=checks,next_unresolved=end)
    files.write(HERE/'ROUTE_23.json',out);print(out['checked_inputs'],end,flush=True)
if __name__=='__main__':run()
