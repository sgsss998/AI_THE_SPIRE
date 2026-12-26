"""Compare the retained blank-seed original through natural death and probe six native move-cache variations."""
from pathlib import Path
from hashlib import sha256
from .. import campaign,sentry_receipts
from ..background_native import after_boss,review_original
from ..deep_state.gremlin_leader.original import execute
from experiments.ordinary_reward_hooks193.audit import dump,RETAIL

HERE=Path(__file__).resolve().parent


def run():
    text=execute(HERE/"RetailSentries.java","RetailSentries",("monsters.exordium.Sentry","monsters.EnemyMoveInfo","cards.DamageInfo"))
    actual=[l.split("\t")[1:] for l in text.splitlines() if l.startswith("ORIGINAL\t")]
    assert actual==[[str(turn),str(fatal),"3"] for turn in range(2) for fatal in range(3)]
    sources=("monsters.exordium.Sentry","monsters.AbstractMonster","monsters.MonsterGroup","actions.common.RollMoveAction")
    code=dump(sources)
    facts={}
    groups={sources[0]:("getMove(I)V","takeTurn()V"),sources[1]:("createIntent()V","setMove(Ljava/lang/String;BLcom/megacrit/cardcrawl/monsters/AbstractMonster$Intent;IIZ)V"),
            sources[2]:("showIntent()V",),sources[3]:("update()V",)}
    for name,items in groups.items():
        for n in items:facts[name+"."+n]=sha256("\n".join(code[name][n]).encode()).hexdigest()
    folder=campaign.HERE/"background_native/development/random01"
    out=folder/"replays/v51"
    out.mkdir(parents=True,exist_ok=True)
    report=after_boss.compare(folder/"recording",sentry_receipts.__name__)
    campaign.write(out/"COMPARISON.json",report)
    check=review_original.run(folder/"recording",out)
    assert check["natural"] and check["paired"]==check["original_inputs"]==187
    assert check["all_exact_values_match"] and not check["remaining_findings"]
    last=report["rows"][-1]
    assert not last["after"]
    campaign.write(HERE/"RESULT.json",dict(retail=RETAIL,original_cache_tests=actual,original_methods=facts,
        seed=report["seed"],report=campaign.sha(out/"COMPARISON.json"),whole_game=check))

if __name__=="__main__":run()
