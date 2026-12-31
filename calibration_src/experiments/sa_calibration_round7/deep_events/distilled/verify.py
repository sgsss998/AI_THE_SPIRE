"""Compare original CGL card UUIDs against simulator physical IDs in three independent real openings."""
from functools import lru_cache
from tempfile import TemporaryDirectory
import gzip
from ...death_family.thief_rewards.observation.build import build
from ...selection_inventory.card_potions.session import extension
from ...selection_inventory import belt
from ...combat_edges.last_stops.choices.session import cards
from . import sample,candidate

@lru_cache
def reader():
    with TemporaryDirectory() as tmp:return build(tmp,sample.HERE/'physical.cpp','_r7_discovery_evidence')

def group(field):
    return [tuple(x.split('~')) for x in field.split('|') if x]

def verify(j):
    orig=sample.read(sample.HERE/f'NATIVE_{j}.json')
    with gzip.open(sample.HERE/f'QUEUE_{j}.tsv.gz','rt') as stream: trace=[x.rstrip('\n').split('\t') for x in stream]
    opening=next(x for x in reversed(trace) if not x[3] and not x[6] and len(group(x[8]))==12 and [c[0] for c in group(x[7])]==['Discovery','AscendersBane'])
    menu=next(x for x in trace if x[0]=='CARD_REWARD');settled=trace[-1];core=candidate
    e,s,f,initial=sample.at(core,38);env=e._source._env;uid={};old=cards(e)
    for native,model in [(group(opening[7]),old[2]),(group(opening[8]),old[1])]:
        assert len(native)==len(model)
        for (name,uuid,_),card in zip(native,model):
            assert name==e._source._backend.CARD_IDS[card[0]-1] and uuid not in uid;uid[uuid]=card[1]
    assert len(set(uid.values()))==len(uid)==14
    f=sample.step(s,f,70)
    assert sample.keys(f)==[110,111,112] and not f.action_gaps and f.policy_mask==f.supported_actions and not any(f.state.vector[1003:1045])
    qs=belt.kernel().autoplay(env)
    assert len(qs)==1 and tuple(f.state.vector[3223:3233])==tuple(qs[0][1:])
    assert menu[3:6]==['Strike_G|','DiscoveryAction','UseCardAction|'] and [c[0] for c in orig['rows'][-2]['before']['offers']]==[e._source._backend.CARD_IDS[int(f.state.vector[323+i*6])-1] for i in range(3)]
    assert 'skip' not in orig['rows'][-2]['before']['cmds']
    checks=[]
    def verify_frame(native,ui,phase):
        piles=cards(e);x,shuffle,block=reader().read(env)
        assert tuple(map(int,native[1].split(',')))==extension().rng(env)
        assert tuple(map(int,native[2].split(',')))==shuffle
        assert int(f.state.vector[0])==ui['hp'] and int(f.state.vector[901])==ui['en'] and block==ui['block']
        assert [int(f.state.vector[994+52*i]) for i in range(2)]==[m[1] for m in ui['enemies']]
        for index,observed in zip((6,7,8,9),(piles[0],piles[2],piles[1],x)):
            true=group(native[index]);assert len(true)==len(observed)
            for (name,uuid,cost),card in zip(true,observed):
                assert name==e._source._backend.CARD_IDS[card[0]-1]
                if uuid not in uid:
                    assert index==6 and phase=='settled' and card[1] not in uid.values();uid[uuid]=card[1]
                assert uid[uuid]==card[1]
                expected_cost=int(cost);model_cost=card[4] if len(card)>3 else card[2]
                assert model_cost==expected_cost or (name=='AscendersBane' and (model_cost,expected_cost)==(-3,-2))
        checks.append(dict(phase=phase,hand=len(piles[0]),draw=len(piles[2]),discard=len(piles[1]),exhaust=len(x),hp=ui['hp'],block=block,enemy_hp=[m[1] for m in ui['enemies']],card_rng=extension().rng(env),shuffle_rng=shuffle))
    verify_frame(menu,orig['rows'][-2]['before'],'menu')
    f=sample.step(s,f,110+j)
    verify_frame(settled,orig['rows'][-1]['before'],'settled')
    assert not belt.kernel().autoplay(env) and not f.action_gaps and cards(e)[0][0][4]==0
    return dict(branch=j,actual=orig['rows'][-1]['before']['hand'][0][0],original_commands=40,skip=False,pending_strike_id=qs[0][2]-1,physical_target=qs[0][7]-1,checks=checks)
if __name__=='__main__':
    out=[verify(j) for j in range(3)]
    sample.write(sample.HERE/'COMPARISON.json',dict(seed=sample.SEED,branches=out,formal=False))
    print('Three original choices reconciled',flush=True)
