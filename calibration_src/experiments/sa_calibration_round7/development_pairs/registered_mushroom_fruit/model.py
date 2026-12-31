from .inspect import before,HERE
from . import candidate
from ..following_combat.capture import step,legal
from ..registered_round20_effects import native
from ..registered_ordinary_lethal import causal

def snapshot(e,f):
    back=causal.horn.backend(e._source._env)
    hidden=causal.horn.moves(back)
    return dict(page=f.page,legal=legal(f),gaps=f.action_gaps,hp=f.state.vector[0],maximum=f.state.vector[1],
                gold=f.state.vector[2],floor=f.state.vector[3],belt=f.state.vector[17:17+int(f.state.vector[16])],
                offered=f.policy_mask is not None,steps=f.engine_steps,rng={k:hidden[k] for k in ('ai','card','shuffle')},
                cards=causal.horn.cards(back))

def run():
    db=native.previous.campaign.files;results=[]
    for choice,action in (('use',70),('discard',105)):
        e,s,f=before(candidate);rows=[snapshot(e,f)]
        for a in (action,110):
            assert f.supported_actions[a]
            previous=f;f=step(s,f,a)
            assert not candidate.checks.audit_frame(f) and not candidate.checks.audit_transition(previous,a,f)
            rows.append(snapshot(e,f))
        results.append(dict(choice=choice,rows=rows,names={c[0]:e._source._backend.CARD_IDS[c[0]-1]
            for z in rows for pile in z['cards'] for c in pile}))
    db.write(HERE/'MODEL.json',dict(signature=candidate.interface_signature().state_sha256,branches=results))
    print([(b['choice'],[(z['hp'],z['maximum'],z['legal']) for z in b['rows']]) for b in results],flush=True)
if __name__=='__main__':run()
