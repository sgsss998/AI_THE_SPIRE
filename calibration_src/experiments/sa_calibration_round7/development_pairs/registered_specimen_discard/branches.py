"""Exercise every first and replacement click at the same picker, including both Strike objects."""
from ...deep_events.v70_encounters.verify import fork_each
from . import source,edition,session
def run():
    old,job=source.data();e,s,f=source.replay(edition,job,old['prefix']);opened=session.cards(e)
    ids=[c[1] for c in opened[0]]
    assert ids==[4,8,18,5] and set(source.legal(f))==set(range(110,114))
    def apply(f,a):
        g=source.step(s,f,a);assert not edition.checks.audit_frame(g) and not edition.checks.audit_transition(f,a,g)
        assert not g.action_gaps and g.policy_mask==g.supported_actions
        return g
    def branch(ab):
        first,last,undo=ab
        x=apply(f,110+first)
        assert set(source.legal(x))=={110,111,112,172,179}
        public_select=lambda s:110+e._raw.hand_order.remaining.index(s)
        if undo:
            x=apply(x,179);assert e._raw.hand_order.remaining[-1]==first and not e._raw.hand_order.selected
            x=apply(x,public_select(last))
        elif first!=last:x=apply(x,public_select(last))
        order=e._raw.hand_order
        assert order.selected==(last,)
        expected=[ids[i] for i in order.remaining]
        x=apply(x,172);post=session.cards(e)
        assert [c[1] for c in post[0]]==expected and post[1]==opened[1]+(opened[0][last],old_spent) and post[2:]==opened[2:]
        return dict(first=first,final=last,undo=undo,discarded=ids[last],hand=expected,menu=source.legal(x))
    old_spent=tuple(old['before']['piles'][0][1])
    samples=fork_each([(a,b,undo) for a in range(4) for b in range(4) for undo in (False,True)],branch)
    source.campaign.write(source.HERE/'BRANCHES.json',dict(signature=edition.interface_signature().state_sha256,rows=samples))
    print(len(samples),flush=True)
if __name__=='__main__':run()
