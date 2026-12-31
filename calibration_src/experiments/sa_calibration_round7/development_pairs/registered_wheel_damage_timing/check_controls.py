"""Exercise the signed wheel bindings against all four untouched original journal snapshots."""
from copy import deepcopy
import json
from types import SimpleNamespace
from . import candidate,controls,source
from .original import HERE,files,native

def run():
    journal=native.archive(23)/'ACTIONS.jsonl'
    entries=[json.loads(x) for x in journal.read_bytes().splitlines()][45:49]
    def fallback(*args):raise AssertionError('Wheel comparison delegated')
    ops=controls.wrap(SimpleNamespace(original_action=fallback,model_to_original=fallback,inspect=fallback))
    engine,session,frame=source.prepare(candidate);proof=[];rejected=[]
    for row in entries:
        r=ops.inspect(frame,engine,row)
        assert not any(r[x] for x in ('unbound','missing','unmatched_model_actions')) and r['wheel_controls'],(row['index'],r)
        assert sorted(x['action'] for x in r['wheel_controls'])==row['legal']
        for info in r['wheel_controls']:
            command=info['original_command'];aid=info['action']
            assert ops.model_to_original(aid,row,frame,engine)==command
            mapped,why=ops.original_action(dict(row,aid=aid,command=command),frame,engine)
            assert mapped==aid and all(why[k]==v for k,v in info.items() if k not in ('action','original_command'))
            assert ops.original_action(dict(row,aid=aid,command='choose 1'),frame,engine)[0] is None
        for kind in ('different native event','disabled option','different physical potion','wrong current HP',*(['wrong original quote'] if row['index']==48 else [])):
            bad=deepcopy(row);game=bad['before']['raw']['game_state'];ss=game['screen_state']
            if kind=='different native event':ss['event_id']='Golden Shrine'
            elif kind=='disabled option':ss['options'][0]['disabled']=True
            elif kind=='different physical potion':game['potions'][0]['id']='Fire Potion'
            elif kind=='wrong current HP':game['current_hp']+=1
            else:ss['options'][0]['text']='[Prize?] Lose 8 HP.'
            changed=ops.inspect(frame,engine,bad)
            assert len(changed['unbound'])==2 and len(changed['unmatched_model_actions'])==2
            assert ops.model_to_original(110,bad,frame,engine) is None and ops.original_action(bad,frame,engine)[0] is None
            rejected.append([row['index'],kind])
        proof.append(dict(step=row['index'],controls=r['wheel_controls']))
        assert ops.original_action(row,frame,engine)[0]==row['aid']
        frame=source.step(session,frame,row['aid'])
    out=dict(signature=candidate.interface_signature().state_sha256,comparison_source=files.sha(HERE/'controls.py'),journal=files.sha(journal),matched=proof,rejected=rejected)
    files.write(HERE/'CONTROLS.json',out);print(len(proof),len(rejected),flush=True)
if __name__=='__main__':run()
