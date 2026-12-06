"""Check the original Bell confirmation and shelf, and every claim in a natural boss chest."""
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL
from ....endgame_search.tournament import at,step,read,write
from ..first import RUNS
from . import candidate,session
HERE=Path(__file__).resolve().parent
def original():
    original=read(HERE.parents[3]/'event_rewards/ORIGINAL.json')
    assert original['original_jar_sha256']==RETAIL
    rules={k:v for k,v in original['methods'].items() if k.startswith('relics.CallingBell')}
    assert len(rules)==2
    root=HERE.parents[5]/'native_runtime/compact_fixture_neow_bell_seed31/fixture_control/observations'
    stages=[]
    for label,count in [('curse_confirm',None),('three',3),('two',2),('one',1),('proceed',0),('after_proceed',None)]:
        path=root/label/'bridge_snapshot.json';d=read(path);g=d['raw']['game_state'];s=g['screen_state']
        if count is not None:
            assert g['screen_type']=='COMBAT_REWARD' and len(s['rewards'])==count and all(x['reward_type']=='RELIC' for x in s['rewards'])
        elif label=='curse_confirm':
            assert g['screen_type']=='GRID' and s['confirm_up'] and len(s['cards'])==1 and s['cards'][0]['id']=='CurseOfTheBell'
        assert ('CurseOfTheBell' in [x['id'] for x in g['deck']])==(label!='curse_confirm')
        stages.append(dict(stage=label,screen=g['screen_type'],buttons=d['raw']['available_commands'],digest=sha256(path.read_bytes()).hexdigest()))
    tables=dump(('relics.Anchor','relics.Courier','relics.BirdFacedUrn','potions.WeakenPotion'))
    for name in ('relics.Anchor','relics.Courier','relics.BirdFacedUrn'):
        assert not any(s.startswith('onEquip(') for s in tables[name])
    assert not any(s.startswith('canUse(') for s in tables['potions.WeakenPotion'])
    return dict(retail=RETAIL,methods=rules,observed_original_screen_sequence=stages)
def run():
    row=read(HERE.parent/'1716737930-physical-fresh.json');history,=RUNS.glob('*THE_SILENT/1716737930.run');record=read(history)
    results=[]
    for i,order in enumerate([(),*permutations((90,171,3))]):
        e,s,f=at(candidate,row['seed'],row['actions']);v=f.state.vector
        assert f.page==session.PREVIEW and set(a for a,on in enumerate(f.supported_actions) if on)=={105,172}
        assert v[323]==session.gifts.CURSE and v[22]==23
        belt=i%3
        if belt==0:f=step(s,f,105)
        f=step(s,f,172);assert f.page=='COMBAT_REWARD' and session.gifts.event.deck(f.state.vector)[-1]==(session.gifts.CURSE,0)
        if belt==1:f=step(s,f,105)
        moves=[]
        for want in order:
            op=next(110+j for j in range(3) if f.state.vector[322+6*j:324+6*j]==(2,want))
            f=step(s,f,op);assert session.gifts.event.relics(f.state.vector)[-1]==(want,0)
            moves.append(op)
        f=step(s,f,171);w=f.state.vector
        assert (w[0],w[1],w[2],w[3],w[4],w[6],w[12:15],w[17])==(53,66,403,17,2,5,(0,0,1),44 if belt==2 else 0)
        results.append(dict(order=order,public_moves=moves,discard='preview' if not belt else 'reward' if belt==1 else None,
            post_gold=w[2],post_hp=w[0],post_held_relics=session.gifts.event.relics(w),post_belt=w[17:22]))
    actual=[x['key'] for x in record['relics_obtained'] if x['floor']==17]
    write(HERE/'RESULT.json',dict(original=original(),seed=row['seed'],public_prefix=row['actions'],actual_human_relics=actual,
        public_branch_relics=['Anchor','The Courier','Bird-Faced Urn'],branches=results,session_hash=sha256((HERE/'session.py').read_bytes()).hexdigest()))
if __name__=='__main__':run()
