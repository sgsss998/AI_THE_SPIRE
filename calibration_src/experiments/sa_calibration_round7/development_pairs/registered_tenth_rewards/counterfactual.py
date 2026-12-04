from tempfile import TemporaryDirectory
from . import capture,edition,session
from ..following_combat.capture import replay,step,legal
from ...death_family.thief_rewards.observation.build import build


def run():
    p=capture.HERE;io=capture.io;c=io.read(p/'CASE.json');base=io.read(p/'ORIGINAL_asymmetric_mugger.json')
    e,s,f=replay(edition,c['job'],c['prefix'][:-2])
    with TemporaryDirectory() as folder:mod=build(folder,p/'diagnostic.cpp','_r7_recovered_second_act')
    mod.give_pockets(e._source._env,f.engine_steps,base['pockets'])
    f=step(s,f,c['prefix'][-2])
    observed=e._inner.delegate._pickup_purses
    assert observed[:2]==(f.engine_steps,20) and list(observed[3])==base['pockets']==[60,20]
    f=step(s,f,c['prefix'][-1])
    owner=e._inner.delegate._reward
    assert type(owner) is session.TwoPurses and owner.amounts.gold==[(20,1),(19,0)] and f.policy_mask==f.supported_actions
    states=[]
    for r in base['rows']:
        v=f.state.vector
        assert list(v[:4])==[r[k] for k in ('hp','max_hp','gold','floor')]
        states.append(dict(page=f.page,resources=list(v[:4]),legal=legal(f)))
        if 'label' not in r:assert v[6]==5 and r['screen']=='MAP';break
        label=r['label']
        if label=='leave':a=171
        else:
            typ=int(label=='returned');owner=e._inner.delegate._reward
            a=next(a for a,(op,j) in owner.choices.items() if op=='gold' and owner.amounts.gold[j][1]==typ)
        assert a in legal(f);f=step(s,f,a)
    io.write(p/'ASYMMETRIC_PAIRED.json',dict(signature=edition.interface_signature().state_sha256,
        original=io.sha(p/'ORIGINAL_asymmetric_mugger.json'),actual_observed_pockets=observed[3],rows=states))
    print(states,flush=True)


if __name__=='__main__':run()
