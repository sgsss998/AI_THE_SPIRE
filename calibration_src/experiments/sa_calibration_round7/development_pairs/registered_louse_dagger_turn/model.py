from functools import lru_cache
from tempfile import TemporaryDirectory
from ..registered_guardian_bash import model as prior
from ..registered_death_lifecycle import horn
from ..following_combat.capture import step,legal
from . import candidate,native
from .session import CURL,ROWS
from .readers import HERE,pending,build
from ..registered_looter_terminal.audit import read_packed

@lru_cache
def control():
    with TemporaryDirectory() as tmp:return build(tmp,HERE/'guardian.cpp','_r7_guardian19_control')

def source():
    path=HERE.parent/'registered_combat_and_merchant_gifts/originals/19.json.gz'
    return path,read_packed(path)

def live(e,s,f):
    env=e._source._env
    world=horn.family.r3.ordinary.observer().inspect(env);rows=ROWS(f.state.vector)
    cards=horn.cards(horn.backend(env))
    return dict(actors=[dict(kind=r['id'],slot=i,hp=r['hp'],maximum=r['max'],block=r['block'],powers=r['powers'],
        curl=int(rows[i][CURL]),alive=r['targetable']) for i,r in enumerate(world['rows'])],
        ready=world['input'],queue=world['queue'],hand=cards[0],discard=cards[1],draw=cards[2],
        selected=e._raw.hand_order.selected,energy=f.state.vector[901],rng=horn.moves(horn.backend(env)),menu=legal(f))

def prefix(result,where):
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(result['seed'])
    for row in result['rows'][:where]:
        a=row['public_action']
        if a is not None:f=step(s,f,a)
    return e,s,f

def run():
    path,r=source()
    groups=[]
    observed=[z['public_action'] for z in r['rows'][150:153]]
    assert observed==[12,112,172]
    for slot in (0,1,2):
        e,s,f=prefix(r,150);states=[live(e,s,f)];amount=states[0]['actors'][slot]['curl'];a=12+10*slot
        for k in (a,112,172):
            assert f.supported_actions[k]
            prev=f;f=step(s,f,k);assert not candidate.checks.audit_transition(prev,k,f) and not candidate.checks.audit_frame(f)
            states.append(live(e,s,f))
        keyset={c[0] for z in states for name in ('hand','discard','draw') for c in z[name]}
        groups.append(dict(slot=slot,amount=amount,states=states,names={k:e._source._backend.CARD_IDS[k-1] for k in keyset}))
    branches=[]
    for hp in (0,6):
        e,s,f=prefix(r,264);env=e._source._env;before=prior.physical(env)
        if hp:assert control().survive_guardian(env)
        assert f.supported_actions[170]
        end=step(s,f,170)
        branches.append(dict(delta=hp,before=before,after=prior.physical(env),observed_hp=end.state.vector[0],done=end.done,
              initial_monster=f.state.vector[993:1045],final_monster=end.state.vector[993:1045],legal=legal(end)))
    data=dict(signature=candidate.interface_signature().state_sha256,route=native.previous.campaign.files.sha(path),journal=r['journal_sha256'],
              louse=groups,guardian=branches)
    native.previous.campaign.files.write(HERE/'MODEL.json',data)
    print([(g['slot'],[z['actors'][g['slot']]['curl'] for z in g['states']]) for g in groups],
          [(z['delta'],z['after']['hp'],z['final_monster'][7:10]) for z in branches],flush=True)
if __name__=='__main__':run()
