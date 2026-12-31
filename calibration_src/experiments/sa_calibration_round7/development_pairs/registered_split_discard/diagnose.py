import sys
from . import source,session
from ..following_combat.capture import step

def run(i):
    _,case=source.record(i);j=case['source_job'];spec=j['process_rng'];module=source.roster.edition
    e=module.make_engine(process_words=spec['initial_words'],purchase_sound=spec['shop_pitch'])
    s=module.make_session(e);pages=session.decision_pages(s);f=s.reset(j['seed'])
    for a in case['inputs'][:-1]:f=step(s,f,a)
    a=case['inputs'][-1];b=e._source._env
    def detail():
        inner=pages._source;raw=e._raw;w=session.battle.r3.ordinary.observer().inspect(b)
        return session.inspect(inner,raw,b),getattr(e,'_r7_following_split',None),list(inner.action_gaps),[
            n for n,v in enumerate(inner.supported_actions) if v], [x.policy_id for x in raw.bindings], w['alive'],w['queue']
    old=detail();clone=b.clone();codes={x.policy_id:x.simulator_id for x in e._raw.bindings}
    f=step(s,f,a);new=detail();op=getattr(pages,'_last_action',None)
    print(i,op,old[0],new[0],old[1]==new[1],[(ix,x,y) for ix,(x,y) in enumerate(zip(old[1].parent,new[1].parent)) if x!=y] if old[1] and new[1] else [],
          old[2:],new[2:],session.same_move(clone,codes[op],b) if op in codes else 'absent',flush=True)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):run(i)
