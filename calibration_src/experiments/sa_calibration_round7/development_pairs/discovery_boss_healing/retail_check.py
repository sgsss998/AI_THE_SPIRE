from .sources import HERE,campaign
from ...death_family import session as fight
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL

def run():
    result=[]
    assert campaign.sha(JAR)==RETAIL
    for index in (1008,4939):
        dev=campaign.read(HERE/f'CHECKPOINT_{index}.json')
        for pick in range(4):
            path=HERE/f'ORIGINAL_{index}_{pick}.json'
            source=campaign.read(path);assert source['source']==RETAIL
            rows=source['rows'];menu=rows[-2];after=rows[-1];before=rows[-3]
            assert before['command']=='potion use 0' and menu['command']==('skip' if pick==3 else f'choose {pick}')
            assert [c[0] for c in menu['offered']]==source['plan']['offers']
            assert menu['belt']==after['belt']==['Potion Slot','Potion Slot']
            assert menu['actorHp']==after['actorHp']==([259] if index==1008 else [0,30])
            assert len(menu['ids'])==(1 if index==1008 else 2)
            if index==4939:
                assert rows[0]['command']=='play 1 0' and rows[0]['actorHp']==[4,30]
                assert rows[0]['powers'][0]==menu['powers'][0]==after['powers'][0]==[['Weakened',1]]
            added=[c for c in after['hand'] if c[1] not in {x[1] for x in menu['hand']}]
            kept={x[1] for x in menu['hand']}&{x[1] for x in after['hand']}
            assert len(kept)==len(menu['hand'])
            expected=None if pick==3 else source['plan']['offers'][pick]
            assert not added if expected is None else len(added)==1 and added[0][0]==expected and added[0][2]==0
            sim=dev['branches'][pick]
            assert [sim['before']['hp'],sim['after']['hp']]==[menu['hp'],after['hp']]
            assert [m[1] for m in sim['before']['visible']]==menu['actorHp'] and [m[1] for m in sim['after']['visible']]==after['actorHp']
            assert bool(sim['added'])==bool(added)
            assert len(sim['before']['cards'][0])==len(menu['hand']) and len(sim['after']['cards'][0])==len(after['hand'])
            result.append(dict(index=index,action=sim['action'],command=menu['command'],menu_hp=menu['hp'],after_hp=after['hp'],added=expected,
                               original_positions=menu['ids'],monster_hp=menu['actorHp'],all_four_hand_instances_retained=len(kept)==4,file=path.name,sha=campaign.sha(path)))
    timing={}
    pair=[campaign.read(HERE/f)['rows'] for f in ('EXACT.json','EXACT_SLOW.json')]
    for label,rows in zip(('first_ready','after_animation'),pair,strict=True):
        before,menu,end=rows[-3:]
        assert rows[0]['actorHp']==[10,30] and rows[1]['actorHp']==[7,30] and rows[2]['actorHp']==[1,30]
        assert [r['command'] for r in rows[:3]]==['play 7 0','play 5 0','play 3 0']
        assert [r.get('command') for r in (before,menu,end)]==['potion use 0','skip',None]
        assert [r['hp'] for r in (before,menu,end)]==[56,56,61] and all(r['actorHp']==[0,30] for r in (before,menu,end))
        target=[['Weakened',1]] if label=='first_ready' else []
        assert all(r['powers'][0]==target and r['gone']==[True,False] for r in (before,menu,end))
        timing[label]=dict(commands=[r.get('command') for r in rows],corpse_at_offer=menu['powers'][0],hp=[before['hp'],menu['hp'],end['hp']],cards=[x[0] for x in menu['offered']])
    assert timing['first_ready']['cards']==timing['after_animation']['cards']
    simulations=campaign.read(HERE/'CHECKPOINT_4939.json')['branches']
    assert all(b['before']['visible'][0][fight.STATUS['WEAK']]==b['after']['visible'][0][fight.STATUS['WEAK']]==0 for b in simulations)
    methods=dump(('monsters.AbstractMonster#updateDeathAnimation','relics.ToyOrnithopter#onUsePotion','potions.SkillPotion#use','helpers.MonsterHelper#getEncounter','monsters.city.BronzeAutomaton#takeTurn'))
    toy=next(iter(methods['relics.ToyOrnithopter'].values()))
    assert any('HealAction.<init>' in x for x in toy) and any('ICONST_5' in x for x in toy)
    retail_attack=next(iter(methods['potions.SkillPotion'].values()))
    assert any('DiscoveryAction.<init>' in x for x in retail_attack)
    campaign.write(HERE/'RETAIL_CHECK.json',dict(jar=RETAIL,cases=result,healing_hook=toy,discovery_action=retail_attack,corpse_timing=timing,animation_cleanup=next(iter(methods['monsters.AbstractMonster'].values())),
        first_ready_literal_disagreement='Dead small slime retains Weak 1 until the original death animation finishes; stable comparison uses 0.'))
if __name__=='__main__':run()
