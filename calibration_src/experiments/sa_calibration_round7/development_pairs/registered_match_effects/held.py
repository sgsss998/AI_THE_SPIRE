"""Exercise either choice of potion ownership on all 132 ordered pairs and discard midway in each first position."""
from itertools import permutations
from ...deep_events.v70_encounters.verify import fork_each
from . import source,session,edition

def run():
    c=source.campaign.read(source.HERE/'CASE_4368.json')
    e,s,f=source.replay(edition,c['job'],c['prefix'])
    f=source.step(s,source.step(s,f,110),110)
    before=session.old.board.deck(f.state.vector)
    faces=source.faces(e,f)
    def allow(g):
        b=session.old.board.read_board(e._raw,e._match_game.attempts)
        mask=set(b.bindings())|({105} if g.state.vector[17] else set())
        assert set(source.legal(g))==mask and g.policy_mask==g.supported_actions and not g.action_gaps
        return {wire-81:a for a,wire in b.bindings().items()}
    def take(g,a):
        h=source.step(s,g,a)
        assert not edition.checks.audit_frame(h) and not edition.checks.audit_transition(g,a,h)
        return h
    def pair(spec):
        a,b=spec
        x=take(f,allow(f)[a]);y=take(x,allow(x)[b]);allow(y)
        got=session.old.board.deck(y.state.vector)
        winner=faces[2*a]==faces[2*b]
        assert got==before+((tuple(faces[2*b:2*b+2]),) if winner else ())
        assert f.state.vector[17:22]==x.state.vector[17:22]==y.state.vector[17:22]
        return [a,b,winner]
    def drop(a):
        x=take(f,allow(f)[a]);old=allow(x)
        y=take(x,105);assert old==allow(y) and x.state.vector[17] and not y.state.vector[17]
        assert source.faces(e,y)==faces and session.old.board.read_board(e._raw,5).first==a
        b=next(pos for pos in allow(y) if faces[2*pos]==faces[2*a])
        z=take(y,allow(y)[b]);allow(z)
        assert not z.state.vector[17] and session.old.board.deck(z.state.vector)==before+(tuple(faces[2*b:2*b+2]),)
        return [a,b]
    results=dict(index=4368,signature=edition.interface_signature().state_sha256,pairs=fork_each(permutations(range(12),2),pair),midway_drops=fork_each(range(12),drop))
    source.campaign.write(source.HERE/'HELD_PAIRS.json',results)
    print(len(results['pairs']),len(results['midway_drops']),flush=True)
if __name__=='__main__':run()
