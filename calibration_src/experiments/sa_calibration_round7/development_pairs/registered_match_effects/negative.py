"""Challenge mechanism gates, stale inputs, consume-only bottle slots and physically mismatched payouts."""
from dataclasses import replace
from silent_env.interface import InterfaceMismatch
from silent_env.runtime import StaleFrameError,UnverifiedSemanticsError
from . import source,edition,session

def run():
    case=source.campaign.read(source.HERE/'CASE_4368.json')
    e,s,f=source.replay(edition,case['job'],case['prefix'])
    v=f.state.vector
    assert session.eligible(v) and set(source.legal(f))=={105,110}
    rejections=[]
    for relic in ('OMAMORI','DARKSTONE_PERIAPT','CERAMIC_FISH','FROZEN_EGG','TOXIC_EGG','MOLTEN_EGG'):
        w=list(v);w[32]=session.old.matching.relic_id(relic)
        assert not session.eligible(w),relic
        rejections.append(relic)
    for name in ('FRUIT_JUICE','ENTROPIC_BREW'):
        w=list(v);w[17]=next(k for k,n in source.pos.POT.items() if n==name)
        assert not session.eligible(w)
        rejections.append(name)
    for offset in (17,32):
        w=list(v);w[offset]=123456
        assert not session.eligible(w)
        rejections.append('unknown_'+str(offset))
    def rejected(name,fn,err):
        mark=e._source._env.steps
        try:fn()
        except err:pass
        else:raise AssertionError(name)
        assert e._source._env.steps==mark
        rejections.append(name)
    f=source.step(s,source.step(s,f,110),110)
    rejected('not drinkable',lambda:s.step(70,frame_id=f.frame_id,action_version=f.action_version),(InterfaceMismatch,UnverifiedSemanticsError,ValueError))
    rejected('unknown action version',lambda:s.step(110,frame_id=f.frame_id,action_version='past'),(InterfaceMismatch,ValueError))
    prev=f;f=source.step(s,f,105)
    rejected('discarding twice',lambda:s.step(105,frame_id=f.frame_id,action_version=f.action_version),(InterfaceMismatch,UnverifiedSemanticsError,ValueError))
    rejected('stale pre-discard request',lambda:s.step(110,frame_id=prev.frame_id,action_version=prev.action_version),StaleFrameError)
    tiles=source.faces(e,f)
    f=source.step(s,f,110+4)
    before=session.old.board.read_board(e._raw,e._match_game.attempts)
    prior=e._raw.state.vector
    aid=next(a for a,raw in before.bindings().items() if raw==81+6)
    f=source.step(s,f,aid)
    after=session.old.board.read_board(e._raw,e._match_game.attempts);post=e._raw.state.vector
    session.old.receipt(tiles,before,after,6,prior,post,False)
    for cell,n in ((0,'current HP'),(1,'maximum HP'),(2,'gold'),(17,'bottle'),(33,'relic count'),(706+2*int(prior[22]),'appended physical card')):
        w=list(post);w[cell]+=1
        rejected('altered '+n,lambda:session.old.receipt(tiles,before,after,6,prior,tuple(w),False),InterfaceMismatch)
    wrong=list(after.card_ids);wrong[3]+=1
    rejected('unrelated tile changed',lambda:session.old.receipt(tiles,before,replace(after,card_ids=tuple(wrong)),6,prior,post,False),InterfaceMismatch)
    source.campaign.write(source.HERE/'NEGATIVE.json',dict(signature=edition.interface_signature().state_sha256,rejected=rejections))
    print(len(rejections),flush=True)
if __name__=='__main__':run()
