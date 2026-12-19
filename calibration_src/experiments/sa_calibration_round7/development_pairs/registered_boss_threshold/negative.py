"""Prove that a different move, poison amount, receipt or physical target group cannot unlock this interface."""
from dataclasses import replace
from . import edition,source,session
from .observer import reader
from ..following_combat.capture import step

def run(i):
    e,s,full=source.at(i,edition)
    node=s
    while not isinstance(node,session.ordinary.r3.TransitionSession):
        node=next(v for k,v in vars(node).items() if k in ('delegate','base','owner','_owner'))
    pages=node.pages
    before=pages._source
    seen=reader().current(e._source._env)
    step(s,full,170)
    after=pages._source
    w=session.ordinary.r3.ordinary.observer().inspect(e._source._env)
    accepted=session.birth(before,after,170,(before,seen),w)
    assert accepted and session.physical(session.base.ROWS(after.state.vector),w)
    mismatches={}
    for label,(action,packet,move,facts) in {
        'different command':(169,before,seen,w),
        'stale observation':(170,after,seen,w),
        'unrelated intended move':(170,before,('goop',*seen[1:]),w),
        'extra poison':(170,before,(*seen[:-1],seen[-1]+1),w),
        'different native hp':(170,before,(*seen[:2],seen[2]+1,*seen[3:]),w),
        'different turn':(170,before,(*seen[:4],seen[4]+1,seen[5]),w),
        'opposite specimen holding':(170,before,seen,dict(w,has_specimen=not w['has_specimen'])),
    }.items():
        mismatches[label]=session.birth(before,after,action,(packet,move),facts) is None
    for label,offset in (('wrong first birth hp',994),('wrong second birth maximum',1099),
                         ('wrong corpse position',1045),('wrong combat room',6),('wrong subsequent turn',902)):
        v=list(after.state.vector);v[offset]+=1
        changed=replace(after,state=replace(after.state,vector=tuple(v)))
        mismatches[label]=session.birth(before,changed,170,(before,seen),w) is None
    for label,key,value in (('missing physical target order','physical_order',[0,1,2]),('wrong living count','alive',3)):
        mismatches[label]=not session.physical(session.base.ROWS(after.state.vector),dict(w,**{key:value}))
    actors=[dict(m) for m in w['rows']];actors[1]['targetable']=True
    mismatches['targetable dead boss']=not session.physical(session.base.ROWS(after.state.vector),dict(w,rows=actors))
    assert all(mismatches.values()),mismatches
    return dict(index=i,native=seen,conditions=mismatches)
if __name__=='__main__':
    source.campaign.write(source.HERE/'NEGATIVE.json',dict(runtime=edition.interface_signature().state_sha256,
                        cases=[run(i) for i in (759,1034)]))
