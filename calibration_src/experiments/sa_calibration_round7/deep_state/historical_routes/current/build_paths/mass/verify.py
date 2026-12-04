"""Check the public curse is continuous and every offered reward settles against the physical stock."""
from pathlib import Path
from hashlib import sha256
from ...first import HERE,read,write,CARD
from ...automaton.verify import at,step
from . import session,candidate

def check(choice):
    q=read(HERE/'build_paths/moai-catalyst.json');e,s,f=at(candidate,q['seed'],q['actions'][:-1]);holder=e._inner.delegate;raw=holder._capture;captured=[]
    def observe(source):
        captured.append((holder._prior,source))
        return raw(source)
    holder._capture=observe
    before=session.room.game.deck(f.state.vector);assert len(before)==36 and before[-1]==(session.mass.PARASITE,0)
    f=step(s,f,q['actions'][-1]);raw_before,raw_after=captured[-1]
    assert session.room.game.deck(raw_before.state.vector)==before[:-1] and session.room.game.deck(raw_after.state.vector)==before
    assert f.page=='COMBAT_REWARD' and f.policy_mask==f.supported_actions and session.room.game.deck(f.state.vector)==before
    assert f.state.vector[0]==81 and f.state.vector[2]==317 and f.state.vector[12:15]==(1,1,1) and f.state.vector[17:19]==(22,0)
    ops=[];keys=(1,1,1)
    def use(action):
        nonlocal f
        assert f.supported_actions[action];f=step(s,f,action);ops.append(action)
    def take(kind,index=0):
        goods=holder._reward
        mapped=[a for a,(k,j) in goods.choices.items() if k==kind]
        use(mapped[index])
    if choice is not None:
        if choice==2:
            use(105);assert not any(f.state.vector[17:22])
        if choice!=1:
            take('gold');assert f.state.vector[2]==337
        take('potion');assert f.state.vector[17:19]==((13,0) if choice==2 else (22,13))
        take('open')
        options=[(CARD[int(f.state.vector[323+6*i])],int(f.state.vector[324+6*i])) for i in range(3)]
        assert options==[('DEADLY_POISON',1),('PREDATOR',0),('TERROR',0)]
        off=323+6*choice;selected=tuple(int(v) for v in f.state.vector[off:off+2]);take('card',choice)
        assert session.room.game.deck(f.state.vector)==before+(selected,)
        if choice==1:
            take('gold');assert f.state.vector[2]==337
    take('proceed')
    assert f.state.vector[6]==5 and f.state.vector[0]==81 and f.state.vector[12:15]==keys
    assert f.state.vector[2]==(317 if choice is None else 337) and len(session.room.game.deck(f.state.vector))==(36 if choice is None else 37)
    return dict(choice=choice,actions=ops,hp=f.state.vector[0],wallet=f.state.vector[2],belt=f.state.vector[17:19],cards=int(f.state.vector[22]),page=f.page)
def run():
    evidence=read(HERE.parents[1]/'box_rewards/RESULT.json');assert evidence['original_soul_appends_exact_entity']
    results=[]
    for c in (None,0,1,2):
        results.append(check(c));print(results[-1],flush=True)
        write(Path(__file__).with_name('RESULT.json'),dict(original=evidence['original_signature'],original_prerequisite='deep_state/box_rewards/RESULT.json',source='build_paths/moai-catalyst.json',prefix=1010,
             basis='Public deck includes one Parasite at the time of implant. The kernel commits the same card at victory; it must be preserved once.',cases=results,session_source_sha256=sha256(Path(__file__).with_name('session.py').read_bytes()).hexdigest()))
if __name__=='__main__':run()
