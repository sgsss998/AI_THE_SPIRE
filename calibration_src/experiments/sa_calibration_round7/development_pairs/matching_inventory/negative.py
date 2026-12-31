"""Change one measured input or payout at a time on a real retained simulation branch."""
from dataclasses import replace
from pathlib import Path
from silent_env.interface import InterfaceMismatch
from ... import campaign
from ...event_results.session import relics
from ...match_board.observation import faces
from ..following_combat.capture import replay,step
from . import edition,positions,session

def run():
    i=3865;c=campaign.read(positions.HERE/f'CASE_{i}.json');e,s,f=replay(edition,c['job'],c['prefix'])
    f=step(s,f,105);f=step(s,step(s,f,110),110)
    board=session.board;cells=faces(e,f);pick=[n for n in range(12) if cells[2*n+1] and e._source._backend.CARD_IDS[cells[2*n]-1]=='Neutralize']
    first,second=pick
    f=step(s,f,110+first)
    game=e._match_game;before=board.read_board(e._raw,game.attempts);prior=e._raw.state.vector
    aid=next(a for a,b in before.bindings().items() if b==81+second)
    f=step(s,f,aid);after=board.read_board(e._raw,e._match_game.attempts);post=e._raw.state.vector
    session.receipt(cells,before,after,second,prior,post,False)
    failures={}
    def reject(name,fn):
        try:fn()
        except InterfaceMismatch as exc:failures[name]=str(exc)
        else:raise AssertionError(name+' was incorrectly accepted')
    end_slot=706+2*(int(post[22])-1)
    for name,slot,delta in [('hp',0,1),('max_hp',1,1),('gold',2,9),('red_key',12,1),('other_bottle',18,1),('relic_counter',33,1),
                            ('prior_deck_identity',706,1),('appended_card',end_slot,1),('lost_upgrade',end_slot+1,-1)]:
        current=list(post);current[slot]+=delta
        reject(name,lambda:session.receipt(cells,before,after,second,prior,tuple(current),False))
    changed=list(after.card_ids);changed[(second+1)%12]+=1
    reject('unrelated_physical_face',lambda:session.receipt(cells,before,replace(after,card_ids=tuple(changed)),second,prior,post,False))
    # Only parties whose complete obtain hooks were checked can use this new route.
    excluded={}
    for relic in session.rules['excluded_effects']:
        v=list(prior);v[32]=session.matching.relic_id(relic)
        excluded[relic]=not session.supported(v);assert excluded[relic]
    return dict(seed=c['seed'],candidate=edition.interface_signature().state_sha256,actual_pair=pick,
                actual_card=['Neutralize',1],actual_receipt_passed=True,rejected=failures,outside_new_path=excluded)
if __name__=='__main__':campaign.write(positions.HERE/'NEGATIVE.json',run())
