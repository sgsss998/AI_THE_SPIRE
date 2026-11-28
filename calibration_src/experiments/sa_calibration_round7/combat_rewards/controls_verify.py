from pathlib import Path
from experiments.ordinary_reward_hooks193.audit import JAR,RETAIL,dump
from experiments.reward_mask_parity193.verify import retail as command_rules
from experiments.sa_calibration_round6.reference import read,write,sha
from ..event_rewards import verify as events
from ..wall.verify import step,legal
from . import candidate,survey


def evidence(row,subtype):
    e=candidate.make_engine();s=candidate.make_session(e);f=s.reset(row['seed'])
    for a in row['actions']:
        f=step(s,f,a)
    receipt=dict(seed=row['seed'],kind=subtype,clicked=[])
    def click(a):
        nonlocal f
        f=step(s,f,a);receipt['clicked'].append(a)
    if subtype=='full':
        while not all(f.state.vector[17:19]):
            choices=[i for i in legal(f) if 110<=i<170]
            assert choices
            click(choices[-1])
        initial=f
        i=next(i for i in legal(f) if 110<=i<170 and f.state.vector[322+6*(i-110)]==3)
        click(i)
        assert f.state.vector==initial.state.vector and f.engine_steps==initial.engine_steps and f.frame_id!=initial.frame_id
        click(105)
        potion=f.state.vector[323+6*(i-110)]
        click(i)
        assert f.state.vector[17]==potion
    elif subtype=='sozu':
        assert not any(f.state.vector[17:19])
        while (choices:=[i for i in legal(f) if 110<=i<170]):
            ri=choices[-1]
            n=sum(1 for i in range(322,382,6) if f.state.vector[i]==3)
            click(ri)
            assert sum(1 for i in range(322,382,6) if f.state.vector[i]==3)==n-1
            assert not any(f.state.vector[17:19])
    click(171)
    assert f.state.vector[6]==5
    return receipt


def main():
    assert sha(JAR)==RETAIL
    t=dump(('rewards.RewardItem','characters.AbstractPlayer','relics.CeramicFish'))
    b=t['rewards.RewardItem']['claimReward()Z']
    i=next(i for i,x in enumerate(b) if 'LDC Sozu' in x)
    end=next(j for j in range(i,len(b)) if '251: ICONST_0' in b[j])+2
    snippet=b[i:end]
    assert any('.obtainPotion(' in x for x in snippet) and snippet[-1].endswith('IRETURN')
    assert any('.flash()' in x for x in snippet[:14]) and any('ICONST_1' in x for x in snippet[:14])
    player=t['characters.AbstractPlayer']['obtainPotion(Lcom/megacrit/cardcrawl/potions/AbstractPotion;)Z']
    assert any('INSTANCEOF com.megacrit.cardcrawl.potions.PotionSlot' in x for x in player)
    assert any('ArrayList.set(' in x for x in player)
    ceramic=t['relics.CeramicFish']['onObtainCard(Lcom/megacrit/cardcrawl/cards/AbstractCard;)V']
    assert any('BIPUSH 9' in x for x in ceramic) and any('.gainGold' in x for x in ceramic)
    rows=events.cases()
    sozu=next(r for r in rows if r['seed']==1002813177993231857)
    full=next(r for r in rows if r['seed']==1736316060915723507)
    receipts=[evidence(sozu,'sozu'),evidence(full,'full')]
    write(survey.HERE/'POTION_CONTROLS.json',dict(original_game_sha256=RETAIL,cm_and_belt=command_rules(),
                     original_claim=snippet,original_obtain=player,ceramic_pickup=ceramic,receipts=receipts))


if __name__=='__main__':main()
