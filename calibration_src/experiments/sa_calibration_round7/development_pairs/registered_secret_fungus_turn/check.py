"""Cross-check the published spent corpse, every action and all card and random witnesses."""
from pathlib import Path
from ..registered_secret_fungus import verify
from ..registered_secret_fungus.source import d,step,snapshot,replay
from . import candidate
HERE=Path(__file__).resolve().parent
def run():
    case=d.read(verify.HERE/'CASE_9111.json');file,doc=verify.original('1_end')
    e,s,f=replay(candidate,case['job'],case['actions'][:-2])
    links={};result=[]
    for i,row in enumerate(doc['rows']):
        b=snapshot(e,f);v=f.state.vector
        if i==3:
            assert not any(v[1003:1045])
            assert row['witness']['enemies'][0]['powers']=={} and b['rows']['rows'][0]['powers']=={'CHOKED':3,'SPORE_CLOUD':2}
            b['rows']['rows'][0]['powers']={}
        verify.compare(row,b,links)
        rights=verify.rights(row);assert rights==[j for j,k in enumerate(f.supported_actions) if k] and f.policy_mask==f.supported_actions and not f.action_gaps
        assert not candidate.checks.audit_frame(f)
        result.append(dict(phase=row['command'],turn=row['turn'],rights=rights,steps=f.engine_steps,signature=f.state.state_version))
        if i<3:
            act=(0,111,170)[i];n=step(s,f,act);assert not candidate.checks.audit_transition(f,act,n);f=n
    d.write(HERE/'ORIGINAL_END_CHECK.json',dict(original=d.sha(file),physical_ids=len(links),signature=candidate.interface_signature().state_sha256,rows=result))
    print('Matched',len(result),'including second turn',result[-1]['rights'])
if __name__=='__main__':run()
