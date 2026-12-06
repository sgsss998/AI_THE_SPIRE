from ..registered_looter_terminal.audit import read_packed
from ..following_combat.capture import step,legal
from . import candidate,session,native
from .real import HERE

def snapshot(e,f):
    env=e._source._env;w=session.battle.r3.ordinary.observer().inspect(env);num=session.known.horn.moves(session.known.horn.backend(env))
    m=session.ROWS(f.state.vector)[0];piles=session.known.horn.cards(session.known.horn.backend(env))
    return dict(physical=w['rows'][0],hp=int(m[1]),block=int(m[3]),metal=int(m[session.METAL]),asleep=int(m[session.ASLEEP]),
        weak=int(m[session.battle.STATUS['WEAK']]),intent=int(m[7]),source_intent=num['rows'][0]['move_name'],rng={k:num[k] for k in ('ai','card','shuffle')},
        hand=piles[0],discard=piles[1],draw=piles[2],selected=e._raw.hand_order.selected,menu=legal(f),energy=f.state.vector[901])

def run():
    src=HERE/'originals/21.json.gz';r=read_packed(src)
    groups=[]
    for delta in (0,4):
        e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(r['seed'])
        for rec in r['rows'][:72]:
            if rec['public_action'] is not None:f=step(s,f,rec['public_action'])
        before=snapshot(e,f);env=e._source._env
        if delta:assert session.probe().cover_damage(env,env.steps,before['hp'],before['block'],delta)
        states=[before]
        for rec in r['rows'][72:75]:
            a=rec['public_action'];assert f.supported_actions[a]
            prev=f;f=step(s,f,a);assert not candidate.checks.audit_transition(prev,a,f)
            assert not candidate.checks.audit_frame(f);states.append(snapshot(e,f))
        keys={c[0] for z in states for k in ('hand','draw','discard') for c in z[k]}
        groups.append(dict(shield=delta,states=states,names={k:e._source._backend.CARD_IDS[k-1] for k in keys}))
    db=native.louse.previous.campaign.files
    db.write(HERE/'MODEL.json',dict(signature=candidate.interface_signature().state_sha256,replay=db.sha(src),journal=r['journal_sha256'],branches=groups))
    print([(b['shield'],[(v['hp'],v['block'],v['asleep'],v['metal']) for v in b['states']]) for b in groups])
if __name__=='__main__':run()
