from . import source,candidate
from ..following_combat.capture import replay,step
def run():
    i=4704;_,z=source.record(i);c=source.roster.d.read(source.HERE/f'CASE_{i}.json')
    e,s,f=replay(candidate,z['source_job'],z['inputs'][:c['start']]);out=[]
    for j,a in enumerate([*c['actions'],110,172]):
        if not f.supported_actions[a]:break
        prev=f;f=step(s,f,a);issues=candidate.checks.audit_frame(f);trans=candidate.checks.audit_transition(prev,a,f)
        out.append(dict(step=c['start']+j+1,issues=issues,transition=trans,actor_count=int(f.state.vector[1770]),gaps=f.action_gaps))
    source.roster.d.write(source.HERE/'PARENT_FINDINGS.json',dict(signature=candidate.interface_signature().state_sha256,rows=out))
    print([(r['step'],r['issues'],r['transition']) for r in out if r['issues'] or r['transition']],flush=True)
if __name__=='__main__':run()
