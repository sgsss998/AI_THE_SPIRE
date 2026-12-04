"""Reject damage on the wrong body, a fake draw, reused objects, wrong spent card and stale/illegal controls."""
from dataclasses import replace
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from silent_env.interface import InterfaceMismatch
from . import source,edition,session
def run():
    case,job=source.data();e,s,f=source.replay(edition,job,case['prefix'][:-1]);old=session.cards(e)
    g=source.step(s,f,11);fresh=session.cards(e)
    assert session.opened(f,g,11,0,old,fresh)
    out=[]
    def fails(tag,ok):
        assert not ok,tag
        out.append(tag)
    fails('wrong physical target',session.opened(f,g,11,2,old,fresh))
    fails('wrong played card',session.opened(f,g,10,0,old,fresh))
    fails('wrong duplicate Strike',session.opened(f,g,11,0,old,((fresh[0][0],*fresh[0][1:-1],fresh[0][0]),*fresh[1:])))
    fails('draw pile missing card',session.opened(f,g,11,0,old,(fresh[0],fresh[1],fresh[2][:-1],*fresh[3:])))
    fails('prematurely discarded attack',session.opened(f,g,11,0,old,(fresh[0],fresh[1]+(old[0][1],),*fresh[2:])))
    for name,cell in [('gold',2),('energy',901),('left damage',994),('right damage',1098)]:
        vec=list(g.state.vector);vec[cell]+=1
        fails(name,session.opened(f,replace(g,state=replace(g.state,vector=tuple(vec))),11,0,old,fresh))
    def rejects(label,act,frame,ver,kind):
        initial=session.cards(e);steps=e._source._env.steps
        try:s.step(act,frame_id=frame,action_version=ver)
        except kind:pass
        else:raise AssertionError(label)
        assert initial==session.cards(e) and steps==e._source._env.steps
        out.append(label)
    for act in (114,170,172,173,179):rejects('unavailable '+str(act),act,g.frame_id,g.action_version,(UnverifiedSemanticsError,ValueError,RuntimeError))
    rejects('stale source',110,f.frame_id,f.action_version,StaleFrameError)
    rejects('wrong version',110,g.frame_id,'past',(InterfaceMismatch,ValueError))
    source.campaign.write(source.HERE/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,rejected=out))
    print(len(out),flush=True)
if __name__=='__main__':run()
