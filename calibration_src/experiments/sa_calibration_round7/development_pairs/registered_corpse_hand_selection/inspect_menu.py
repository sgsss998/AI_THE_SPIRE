import gzip,json
from . import capture,candidate
def run():
    c=next(x for x in capture.survey.d.read(capture.survey.HERE/'SOURCE_48.json')['cases'] if x['index']==4210)
    inputs=json.loads(gzip.decompress((capture.survey.old.NEW/c['path']).read_bytes()))['row']['actions']
    from ..following_combat.capture import step
    from ..following_combat.session import decision_pages
    opt=c['job']['process_rng'];e=candidate.make_engine(process_words=opt['initial_words'],purchase_sound=opt['shop_pitch']);s=candidate.make_session(e);p=decision_pages(s);f=s.reset(c['job']['seed'])
    for a in inputs:f=step(s,f,a)
    for a in (None,110):
        if a is not None:f=step(s,f,a)
        raw=e._raw;root=p._source
        print('user',f.page,f.engine_steps,list(f.action_gaps),[a for a,n in enumerate(f.supported_actions) if n],flush=True)
        print('low',root.page,root.engine_steps,list(root.action_gaps),[a for a,n in enumerate(root.supported_actions) if n],'at_pages',p._last_action,p._current.action_gaps,flush=True)
        print('caps',[(b.policy_id,b.simulator_id,b.operation) for b in raw.bindings],raw.hand_order,flush=True)
        print('phys',raw.choice_metadata['selection'],flush=True)
if __name__=='__main__':run()
