from . import source,session,edition
def run(index):
    job,r,_=source.inputs(index);n=r['first_semantic']['step'];e,s,f=source.replay(edition,job,r['actions'][:n-1])
    steps=[];env=e._source._env
    for a in r['actions'][n-1:n+4]:
        state=source.snap(e,f);state.update(ring=session.kernel().inspect(env),next=a);steps.append(state)
        prev=f;f=source.step(s,f,a);state['issues']=edition.checks.audit_transition(prev,a,f)
    source.campaign.write(source.HERE/f'FIXED_{index}.json',dict(signature=edition.interface_signature().state_sha256,n=n,steps=steps))
    for x in steps:print(index,x['next'],x['ring'],x['issues'],[i for i in x['pending'] if i],flush=True)
if __name__=='__main__':
    for i in source.CASES:run(i)
