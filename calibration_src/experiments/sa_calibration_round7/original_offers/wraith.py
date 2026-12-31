"""Pin the original and simulator signs to actual Wraith Form turns in the random04 retail recording."""
from pathlib import Path
import json
from experiments.ordinary_reward_hooks193.audit import dump,JAR,RETAIL
from experiments.sa_calibration_round6.reference import sha,write
from .resolved import signed_powers

ROOT=Path(__file__).resolve().parents[1]

def run():
    assert sha(JAR)==RETAIL
    classes=('powers.WraithFormPower','powers.IntangiblePlayerPower','cards.green.WraithForm')
    methods=dump(classes)
    end=methods[classes[0]]['atEndOfTurn(Z)V']
    play=next(v for k,v in methods[classes[2]].items() if k.startswith('use('))
    assert any('DexterityPower.<init>' in line for line in end)
    assert any('WraithFormPower.amount:I' in line for line in end)
    assert any('WraithFormPower.<init>' in line for line in play) and any('IntangiblePlayerPower.<init>' in line for line in play)
    src=ROOT.parents[1]/'vendor/sts_lightspeed/src/combat'
    rules={}
    for file,label,formula in (('BattleContext.cpp','case CardId::WRAITH_FORM:', 'Actions::DebuffPlayer<PS::WRAITH_FORM>(1)'),
                               ('Player.cpp','case PS::WRAITH_FORM:', 'Actions::DebuffPlayer<PS::DEXTERITY>(-pair.second, false)')):
        section=(src/file).read_text().split(label,1)[1].split('break;',1)[0]
        assert formula in section
        rules[file]=dict(hash=sha(src/file),rule=section.strip())
    journal=ROOT/'background_native/development/random04/recording/ACTIONS.jsonl'
    with journal.open() as source:
        rows=[json.loads(line) for line in source]
    evidence=[]
    for idx,expected in ((145,[2,0,0]),(147,[2,1,0]),(152,[1,0,0]),(155,[0,0,-1]),(158,[0,0,-2])):
        game=rows[idx-1]['after']['raw']['game_state']
        p={x['id']:x['amount'] for x in game['combat_state']['player']['powers']}
        assert p['Wraith Form v2']==-1 and [p.get(x,0) for x in ('IntangiblePlayer','Artifact','Dexterity')]==expected
        assert signed_powers(game,{'wraithform':1})=={'wraithformv2':-1}
        assert signed_powers(game,{'wraithform':-1})!={'wraithformv2':-1}
        evidence.append(dict(index=idx,powers=p))
    write(ROOT/'original_offers/WRAITH.json',dict(original_binary=RETAIL,journal=sha(journal),classes=list(classes),
        end_turn=end,card_play=play,simulator=rules,native_states=evidence))

if __name__=='__main__':run()
