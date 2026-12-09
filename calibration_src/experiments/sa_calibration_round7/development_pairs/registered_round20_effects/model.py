from tempfile import TemporaryDirectory
from . import candidate,native,session
from ..following_combat.capture import step
from ..gremlin_thieves.probe import FIELD
from ..registered_death_lifecycle import horn
from ..registered_looter_terminal.audit import read_packed

def snap(e,env):
    v=env.observe();w=horn.family.r3.ordinary.observer().inspect(env);cards=horn.cards(horn.backend(env));numbers=horn.moves(horn.backend(env))
    return dict(hp=int(v[0]),block=int(v[900]),energy=int(v[901]),no_draw=int(v[FIELD['status_no_draw']]),
        vulnerable=int(v[session.spores.VULNERABLE]),hand=cards[0],discard=cards[1],draw=cards[2],actors=w['rows'],
        ai=numbers['ai'],card=numbers['card'],shuffle=numbers['shuffle'],turn=w['turn'],queue=w['queue'])
def run():
    h=native.HERE;path=h/'originals/20.json.gz';match=read_packed(path)
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(match['seed']);draws=[];spore=[];old=None
    for rec in match['rows'][:127]:
        a=rec['public_action'];i=rec['index']
        if i==127:
            env=e._source._env;b=e._raw
            act=next(p.simulator_id for p in b.bindings if p.policy_id==a)
            for delete in (False,True):
                trial=env.clone();before=snap(e,trial);actor=before['actors'][1]
                if delete:
                    assert session.control().without_spores(trial,1,trial.steps,actor['max'],actor['hp'],actor['powers']['SPORE_CLOUD'])
                altered=snap(e,trial);assert trial.is_valid(act) and trial.step(act)
                spore.append(dict(removed=delete,before=before,fixed=altered,after=snap(e,trial)))
        if a is not None:f=step(s,f,a)
        if i==24:
            assert f.state.vector[FIELD['status_no_draw']]==1
            env=e._source._env;original=snap(e,env)
            with TemporaryDirectory() as tmp:module=session.build(tmp,h/'draw.cpp','_r7_single_draw_control')
            for delete in (False,True):
                trial=env.clone();assert module.attempt(trial,delete)
                draws.append(dict(removed=delete,before=original,after=snap(e,trial)))
        if i==127:
            rows=horn.family.r3.ordinary.rows(f.state.vector)
            assert f.policy_mask is not None and not f.action_gaps
            public=[dict(id=r[0],hp=r[1],block=r[3],powers=[int(x) for x in r[10:]]) for r in rows if r[0]]
    names=sorted({c[0] for r in draws for k in ('before','after') for pile in ('hand','draw','discard') for c in r[k][pile]})
    db=native.previous.campaign.files
    db.write(h/'MODEL.json',dict(signature=candidate.interface_signature().state_sha256,replay=db.sha(path),journal=match['journal_sha256'],
         no_draw=draws,spores=spore,public=public,names={k:e._source._backend.CARD_IDS[k-1] for k in names}))
    print([(r['removed'],len(r['after']['hand']),r['after']['no_draw']) for r in draws],[(r['removed'],r['after']['vulnerable']) for r in spore],flush=True)
if __name__=='__main__':run()
