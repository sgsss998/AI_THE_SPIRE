"""Exercise all 132 ordered first pairs, each occupied belt slot, and the last attempt on each retained board."""
from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
import argparse
from ... import campaign
from ...deep_events.v70_encounters.verify import fork_each
from ...match_board.observation import faces
from ..following_combat.capture import replay,step,legal
from . import edition,session,positions

def one(i):
    folder=positions.HERE;input=folder/f'CASE_{i}.json';c=campaign.read(input);out=folder/f'BRANCHES_{i}.json'
    sig=edition.interface_signature().state_sha256
    if out.exists():
        data=campaign.read(out)
        if data['signature']!=sig or data['case_sha256']!=campaign.sha(input):raise ValueError('Changed retained source or candidate')
        return data
    e,s,intro=replay(edition,c['job'],c['prefix']);base=intro.state.vector
    assert intro.page==session.board.INTRO and intro.policy_mask==intro.supported_actions and not intro.action_gaps
    assert getattr(e._match_game,'checked_inventory',False) and list(base[:3])==c['hp']
    old=session.board.deck(base);tiles=faces(e,intro);ids=e._source._backend.CARD_IDS
    assert [[ids[k-1],u] for k,u in zip(tiles[::2],tiles[1::2],strict=True)]==c['layout']
    drops=[105+j for j,p in enumerate(c['belt']) if p]
    def drop(a):
        f=step(s,intro,a);v=f.state.vector;slot=17+a-105
        assert f.page==intro.page and v[:slot]==base[:slot] and not v[slot] and v[slot+1:26]==base[slot+1:26]
        assert v[32:898]==base[32:898] and faces(e,f)==tiles and f.policy_mask==f.supported_actions
        return dict(action=a)
    assert legal(intro)==sorted([110,*drops])
    checked_drops=[item["action"] for item in fork_each(drops,drop)]
    # The retained native examples with a bottle use the first occupied physical slot before playing.
    if drops:
        intro=step(s,intro,drops[0]);drops=drops[1:]
    rule=step(s,intro,110);f=step(s,rule,110)
    assert all(fr.policy_mask==fr.supported_actions and not fr.action_gaps for fr in (rule,f))
    def current_choice(pos):
        current=e._match_game
        return next(n for n,wire in session.board.read_board(e._raw,current.attempts).bindings().items() if wire==81+pos)
    def pair(ab):
        a,b=ab
        x=step(s,f,current_choice(a))
        assert x.policy_mask==x.supported_actions and len(legal(x))==11+len(drops) and session.board.read_board(e._raw,5).first==a
        y=step(s,x,current_choice(b));v=y.state.vector
        win=tiles[2*a]==tiles[2*b]
        assert y.policy_mask==y.supported_actions and len(legal(y))==(10 if win else 12)+len(drops)
        card=tuple(tiles[2*b:2*b+2]);assert session.board.deck(v)==old+((card,) if win else ())
        assert v[:6]==base[:6] and v[32:322]==base[32:322] and v[12:15]==base[12:15]
        return [a,b,[ids[card[0]-1],card[1]] if win else None]
    paths=fork_each(list(permutations(range(12),2)),pair)
    # A fifth consecutive miss and a hit on the fifth uncover different final payout paths.
    def closing(hit_last):
        g=f;progress=[]
        for attempt in range(5):
            live=session.board.read_board(e._raw,e._match_game.attempts)
            indices=list(live.selectable)
            a,b=next((a,b) for a,b in permutations(indices,2) if (tiles[2*a]==tiles[2*b])==(bool(hit_last) and attempt==4))
            g=step(s,g,current_choice(a));g=step(s,g,current_choice(b));progress.append([a,b])
            assert g.policy_mask==g.supported_actions and not g.action_gaps
        assert g.page==session.board.COMPLETE and legal(g)==sorted([110,*drops]),(i,g.page,legal(g),drops)
        got=session.board.deck(g.state.vector)
        assert got==old+((tuple(tiles[2*b:2*b+2]),) if hit_last else ())
        end=step(s,g,110);assert end.state.vector[6]==5 and session.board.deck(end.state.vector)==got
        return dict(hit_last=hit_last,pairs=progress,returned_to_map=True)
    closings=fork_each([False,True],closing)
    result=dict(index=i,seed=c['seed'],signature=sig,case_sha256=campaign.sha(input),pairs=paths,drops=checked_drops,closings=closings,
                prefix_actions=len(c['prefix']),initial_belt=c['belt'],start_menu=legal(rule),board_mask_verified=True)
    campaign.write(out,result);print(i,len(paths),len(checked_drops),flush=True);return result
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('indices',type=int,nargs='*');cli.add_argument('--workers',type=int,default=2)
    args=cli.parse_args()
    with ProcessPoolExecutor(args.workers) as pool:list(pool.map(one,args.indices or campaign.read(positions.HERE/'POSITIONS.json')['indices']))
