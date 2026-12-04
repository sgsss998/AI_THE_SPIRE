"""Compare a real Jaw Worm thorns death with the unmodified and calibrated natural episode."""
import gzip
from hashlib import sha256
from pathlib import Path
from dataclasses import replace
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ...first import read,write
from ...automaton.verify import at,step
from . import candidate,session

P = Path(__file__).resolve().parent
def legal(f):
    return [i for i,can in enumerate(f.supported_actions) if can]
def run():
    source=P.parent/'feast-snake-continuation.json'
    rec=read(source)
    bundle=P/'VANILLA.json.gz'
    with gzip.open(bundle,'rt') as log:
        import json
        captured=json.load(log)
    assert captured['status']=='settled'
    native=[]
    for row in captured['rows']:
        g=row['snapshot']['game_state']
        c=g['combat_state']
        worm=c['monsters'][0]
        native.append(dict(command=row['command'],turn=c['turn'],actor=worm['id'],hp=worm['current_hp'],
                           block=worm['block'],gone=worm['is_gone'],powers=worm['powers'],
                           fairy=g['potions'][0]['id'],intent=worm['intent']))
    assert [r['command'] for r in native]==['end','potion discard 0',None]
    assert [(r['turn'],r['hp'],r['block'],r['gone']) for r in native]==[(1,2,0,False),(2,0,0,True),(2,0,0,True)]
    assert native[0]['intent']=='ATTACK_DEFEND' and all(r['powers']==[] for r in native[1:])
    assert native[-1]['fairy']=='Potion Slot'
    mc='monsters.exordium.JawWorm'
    ac='actions.common.GainBlockAction'
    tc='powers.ThornsPower'
    methods=dump((mc,ac,tc))
    real={k:next(l for m,l in methods[k].items() if m.startswith(n)) for k,n in
          ((mc,'takeTurn'),(ac,'update'),(tc,'onAttacked'))}
    assert any('isDying' in s for s in real[ac]) and any('isDead' in s for s in real[ac])
    assert any('thrashBlock' in s for s in real[mc]) and any('addToTop' in s for s in real[tc])
    old=read(P.parent/'feast-f44-probe.json')['states'][-1]
    assert old['witness']['rows'][0]['block']==5 and old['buttons']==[] and old['gaps']==['death_boundary_unknown']
    e,s,f=at(candidate,rec['seed'],rec['actions'][:-1])
    before=f
    assert before.state.vector[994]==2 and before.state.vector[996]==0 and before.state.vector[1000]==4
    f=step(s,f,rec['actions'][-1]);v=f.state.vector
    assert (v[994],v[996],v[999])==(0,0,0) and not any(v[1003:1045])
    assert v[1046]==27 and v[1098]==0 and legal(f)==[0,1,2,3,105,170]
    assert f.policy_mask==f.supported_actions and not f.action_gaps
    w=session.family.r3.ordinary.observer().inspect(e._source._env)
    raw=e._raw
    src=f
    node=s
    while not isinstance(node,session.family.r3.TransitionSession):node=next(vars(node)[k] for k in ('delegate','base','owner','_owner') if k in vars(node))
    src=node.pages._source
    for addr,value in ((983,0),(1000,1),(996,5),(1001,0)):
        q=list(before.state.vector);q[addr]=value
        altered=replace(before,state=replace(before.state,vector=tuple(q)))
        assert session.corrected(altered,src,raw,w,170,None) is None
    assert session.corrected(before,src,raw,w,0,None) is None
    f2=step(s,f,105)
    assert not f2.state.vector[17] and f2.state.vector[996]==0 and all(a not in legal(f2) for a in range(10,20))
    before_hp=f2.state.vector[0]
    f3=step(s,f2,0)
    assert f3.state.vector[0]>before_hp and f3.state.vector[996]==0 and f3.state.vector[1046]==27
    write(P/'RESULT.json',dict(seed=rec['seed'],input_count=len(rec['actions']),signed_original_jar=RETAIL,
          original_sha256=sha256(bundle.read_bytes()).hexdigest(),original=native,
          original_method_sha256={k:sha256('\n'.join(lines).encode()).hexdigest() for k,lines in real.items()},
          predecessor_sha256=sha256(source.read_bytes()).hexdigest(),edition=candidate.interface_signature().metadata(),
          remainder_sha256=sha256((P/'session.py').read_bytes()).hexdigest(),
          original_case='controlled native actual Jaw Worm Horde, player has Bronze Scales; first Jaw Worm starts at 2 HP / 0 block and will Thrash',
          old_raw_corpse=old['witness']['rows'][0],old_options=old['buttons'],before_thorns=int(before.state.vector[983]),
          candidate_options=legal(f),candidate_corpse_block=v[996],surviving_middle_hp=v[1046],
          after_discard=legal(f2),after_bandage_hp=f3.state.vector[0],negative_controls=5))
if __name__=='__main__':run()
