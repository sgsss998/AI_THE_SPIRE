"""Replay every natural original command, testing the independently decoded original controls at 233."""
from copy import deepcopy
from types import SimpleNamespace
import json,gzip
from . import candidate,controls,session,source
from .original import HERE,files,native

def run():
    def unknown(*args):raise AssertionError('Expected native Wing binding')
    ops=controls.wrap(SimpleNamespace(original_action=unknown,model_to_original=unknown,inspect=unknown))
    path=native.archive(25)/'ACTIONS.jsonl';journal=[json.loads(x) for x in path.read_bytes().splitlines()]
    src=json.loads(gzip.decompress(source.SOURCE.read_bytes()))
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(src['seed']);rights=None;rejected=[]
    def metrics(g):return [g[k] for k in ('current_hp','max_hp','gold','floor','act')]
    for entry,r in zip(src['rows'],journal,strict=True):
        assert entry['index']==r['index'] and entry['command']==r['command']
        assert list(f.state.vector[:5])==metrics(r['before']['raw']['game_state'])
        a=entry['public_action']
        if a is None:
            assert r['index']==233 and f.page==session.PAGE
            checked=ops.inspect(f,e,r);rights=checked['golden_wing_controls']
            assert not any(checked[k] for k in ('unbound','missing','unmatched_model_actions'))
            assert len(rights)==4 and {x['action'] for x in rights}==set(r['legal'])
            for item in rights:
                label=item['command'];aid=item['action']
                assert ops.model_to_original(aid,r,f,e)==label and ops.original_action(dict(r,aid=aid,command=label),f,e)[0]==aid
                assert ops.original_action(dict(r,aid=aid,command='choose 1'),f,e)[0] is None
            for name in ('wrong_event','wrong_slot','wrong_hp','disabled_button'):
                bad=deepcopy(r);g=bad['before']['raw']['game_state'];ss=g['screen_state']
                if name=='wrong_event':ss['event_id']='Golden Idol'
                if name=='wrong_slot':g['potions'].reverse()
                if name=='wrong_hp':g['current_hp']+=1
                if name=='disabled_button':ss['options'][0]['disabled']=True
                assert ops.original_action(bad,f,e)[0] is None and ops.inspect(f,e,bad)['unbound']
                rejected.append(name)
            a=ops.original_action(r,f,e)[0]
        assert f.supported_actions[a];prev=f;f=source.step(s,f,a)
        if r['index'] in (232,233):
            assert not candidate.checks.audit_frame(f) and not candidate.checks.audit_transition(prev,a,f)
        assert list(f.state.vector[:5])==metrics(r['after']['raw']['game_state']),(r['index'],f.state.vector[:5])
    assert len(journal)==329 and f.done and rights and all(not b for b in f.supported_actions)
    files.write(HERE/'ROUTE_25.json',dict(journal=files.sha(path),reference=files.sha(source.SOURCE),seed=src['seed'],
        signature=candidate.interface_signature().state_sha256,inputs=len(journal),resource_pairs=2*len(journal),
        controls=rights,rejected=rejected,terminal=list(f.state.vector[:5]),controls_source=files.sha(HERE/'controls.py')))
    print(len(journal),list(f.state.vector[:5]),flush=True)
if __name__=='__main__':run()
