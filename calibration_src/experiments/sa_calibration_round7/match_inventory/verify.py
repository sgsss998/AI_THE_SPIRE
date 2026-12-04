"""Replay the four original development stops, verify the physical faces and exercise every first card."""
from pathlib import Path
from hashlib import sha256
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from .. import campaign,merchant_and_matches as release,shop_and_shrine as old
from ..triage import rows
from ..death_family.verify import to,step
from ..wall.verify import legal
from ..match_board.observation import faces
from .session import board

HERE=Path(__file__).resolve().parent


def opened(seed,actions):
    e,s,f=to(release,seed,actions)
    assert f.page==board.INTRO and f.policy_mask==f.supported_actions
    for page in (board.RULES,board.PLAY):
        f=step(s,f,110)
        assert f.page==page and f.policy_mask==f.supported_actions
    return e,s,f


def run():
    old_rows=[r for _,r in rows(campaign.RUNS/"discovery-mix-1000-v46") if any("matchSeen" in c for c in r["cause"])]
    observed=[]
    for rec in old_rows:
        seed=rec["seed"];path=rec["actions"]
        # A previously stranded inventory potion could still be discarded after reaching the invalid menu.
        _,_,f=to(old,seed,path)
        assert f.state.vector[9]==board.EVENT and not any(f.supported_actions)
        while path and path[-1] in range(105,110):path=path[:-1]
        e,s,f=opened(seed,path)
        first=faces(e,f)
        assert tuple(f.state.vector[3127:3151])==first
        options=[]
        for pos in range(12):
            e,s,f=opened(seed,path)
            layout=board.read_board(e._raw,5);start=board.deck(f.state.vector);held=f.state.vector[32:112]
            aid=next(a for a,n in layout.bindings().items() if n==81+pos)
            g=step(s,f,aid);after=board.read_board(e._raw,5)
            assert after.first==pos and after.card_ids[pos]==first[2*pos] and g.policy_mask==g.supported_actions
            match=(pos%2==0)
            other=next(k for k in after.selectable if (first[k*2]==first[2*pos])==match)
            second=next(a for a,n in after.bindings().items() if n==81+other)
            h=step(s,g,second)
            assert board.deck(h.state.vector)==start+((first[2*pos],0),)*int(match)
            assert h.state.vector[32:112]==held and h.state.vector[:3]==f.state.vector[:3]
            options.append(dict(first=pos,second=other,card=first[2*pos],matched=match))
        e,s,f=opened(seed,path)
        drops=[a for a in legal(f) if 105<=a<110]
        if drops:
            original=faces(e,f)
            f=step(s,f,drops[0]);assert f.state.vector[17+drops[0]-105]==0 and original==faces(e,f)
        while f.page==board.PLAY:
            f=step(s,f,next(a for a in legal(f) if 110<=a<122))
        assert f.page==board.COMPLETE and step(s,f,110).state.vector[6]==5
        observed.append(dict(seed=seed,prefix=path,choices=options,belt=drops,full_event_returned_to_map=True))
    assert len(observed)==4
    names=("CallingBell","IncenseBurner","RegalPillow","MeatOnTheBone","BustedCrown","DeadBranch","ToughBandages","BirdFacedUrn","SnakeRing")
    sources=dump(tuple("relics."+n for n in names)+("events.shrines.GremlinMatchGame",))
    known={}
    for name in names:
        methods=sources["relics."+name]
        assert not any(k.startswith(("onObtainCard(","onPreviewObtainCard(")) for k in methods)
        known[name]=sorted(k.partition("(")[0] for k in methods if k.startswith("on"))
    methods=sources["events.shrines.GremlinMatchGame"]
    campaign.write(HERE/"RESULT.json",dict(original_game=RETAIL,original_event={k:sha256("\n".join(v).encode()).hexdigest() for k,v in methods.items() if k.startswith(("update(","buttonEffect("))},
        held_relic_hooks=known,cases=observed))

if __name__=="__main__":run()
